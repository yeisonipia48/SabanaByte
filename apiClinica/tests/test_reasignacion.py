"""Pruebas de integración del servicio de reasignación contra PostgreSQL.

Ejecutar desde ``apiClinica``::

    TEST_DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:55432/sabana_test \
        python -m unittest discover -s tests -v

La URL debe apuntar a una base de datos dedicada de pruebas. Las tablas se
recrean al inicio de cada prueba.
"""

from __future__ import annotations

import os
import unittest
from datetime import date, datetime, time, timedelta

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from alembicApi import models
from auth_deps import UsuarioAutenticado
from estados import EstadoCita, EstadoCupo, EstadoEspera
from main import cancelar_cita
from reasignacion import (
    ModoReasignacion,
    ReasignacionService,
    calcular_ventana_reasignacion,
)
from repository import CitasRepository


class TestPoliticaPlazos(unittest.TestCase):
    """Pruebas puras de la regla de 48 horas, sin base de datos."""

    def test_mas_de_48_horas_es_programada(self) -> None:
        ahora = datetime(2026, 1, 1, 12, 0)
        decision = calcular_ventana_reasignacion(
            ahora + timedelta(hours=72),
            ahora,
        )

        self.assertEqual(decision.modo, ModoReasignacion.PROGRAMADA)
        self.assertEqual(
            decision.fecha_expiracion,
            ahora + timedelta(hours=48),
        )

    def test_menos_de_48_horas_es_inmediata(self) -> None:
        ahora = datetime(2026, 1, 1, 12, 0)
        fecha_cita = ahora + timedelta(hours=12)
        decision = calcular_ventana_reasignacion(fecha_cita, ahora)

        self.assertEqual(decision.modo, ModoReasignacion.INMEDIATA)
        self.assertEqual(decision.fecha_expiracion, fecha_cita)

    def test_cita_vencida_es_urgencia(self) -> None:
        ahora = datetime(2026, 1, 1, 12, 0)
        decision = calcular_ventana_reasignacion(
            ahora - timedelta(minutes=1),
            ahora,
        )

        self.assertEqual(decision.modo, ModoReasignacion.URGENCIA)
        self.assertIsNone(decision.fecha_expiracion)


class TestReasignacionPostgreSQL(unittest.IsolatedAsyncioTestCase):
    """Flujos completos de liberación y reasignación con PostgreSQL."""

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        url = os.getenv("TEST_DATABASE_URL")
        if not url:
            raise unittest.SkipTest(
                "Define TEST_DATABASE_URL para ejecutar las pruebas PostgreSQL."
            )
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]
        cls.database_url = url

    async def asyncSetUp(self) -> None:
        self.engine = create_async_engine(
            self.database_url,
            poolclass=NullPool,
            connect_args={
                "statement_cache_size": 0,
                "prepared_statement_cache_size": 0,
            },
        )
        async with self.engine.begin() as conn:
            await conn.run_sync(models.Base.metadata.drop_all)
            await conn.run_sync(models.Base.metadata.create_all)

        self.session_factory = async_sessionmaker(
            bind=self.engine,
            expire_on_commit=False,
        )
        self.session = self.session_factory()
        self._usuario_secuencia = 0
        self.roles: dict[str, models.Roles] = {}
        for nombre in ("paciente", "medico", "administrador"):
            rol = models.Roles(rol=nombre)
            self.session.add(rol)
            self.roles[nombre] = rol
        await self.session.flush()

    async def asyncTearDown(self) -> None:
        await self.session.close()
        await self.engine.dispose()

    async def _crear_usuario(
        self,
        *,
        rol: str,
        email: str,
    ) -> models.Usuarios:
        self._usuario_secuencia += 1
        usuario = models.Usuarios(
            id_rol=self.roles[rol].id,
            tipo_documento="CC",
            numero_documento=f"U{self._usuario_secuencia:05d}",
            email=email,
            password="prueba",
            is_active=True,
        )
        self.session.add(usuario)
        await self.session.flush()
        return usuario

    async def _crear_paciente(
        self,
        sufijo: str,
    ) -> models.Pacientes:
        usuario = await self._crear_usuario(
            rol="paciente",
            email=f"{sufijo}@paciente.test",
        )
        paciente = models.Pacientes(
            id_usuario=usuario.id,
            nombres=f"Paciente {sufijo}",
            apellidos="Prueba",
            fecha_nacimiento=date(1990, 1, 1),
            telefono="3000000000",
            direccion="Calle 1",
        )
        self.session.add(paciente)
        await self.session.flush()
        return paciente

    async def _crear_medico(
        self,
        *,
        sufijo: str,
        especialidad: str,
    ) -> models.Medicos:
        usuario = await self._crear_usuario(
            rol="medico",
            email=f"{sufijo}@medico.test",
        )
        medico = models.Medicos(
            id_usuario=usuario.id,
            nombres=f"Medico {sufijo}",
            apellidos="Prueba",
            telefono="3100000000",
            tarjeta_profesional=f"TP-{sufijo}",
            especialidad=especialidad,
            consultorio="101",
        )
        self.session.add(medico)
        await self.session.flush()
        return medico

    async def _crear_cupo(
        self,
        *,
        medico: models.Medicos,
        fecha_cita: datetime,
        estado: str = EstadoCupo.DISPONIBLE.value,
    ) -> models.Cupos:
        agenda = models.Agenda_Medicas(
            id_medico=medico.id,
            fecha_inicio=fecha_cita.date(),
            fecha_fin=fecha_cita.date(),
            duracion_cita=30,
            hora_inicio=time(8, 0),
            hora_fin=time(18, 0),
            estado="activo",
        )
        self.session.add(agenda)
        await self.session.flush()

        cupo = models.Cupos(
            id_agenda_medica=agenda.id,
            fecha_cupo=fecha_cita.date(),
            hora_cupo=fecha_cita.time().replace(microsecond=0),
            estado=estado,
        )
        self.session.add(cupo)
        await self.session.flush()
        return cupo

    async def _crear_cita(
        self,
        *,
        cupo: models.Cupos,
        paciente: models.Pacientes,
    ) -> models.Citas:
        cita = models.Citas(
            id_cupo=cupo.id,
            id_paciente=paciente.id,
            motivo_consulta="Prueba",
            estado=EstadoCita.PENDIENTE.value,
        )
        self.session.add(cita)
        cupo.estado = EstadoCupo.OCUPADO.value
        await self.session.flush()
        return cita

    async def _crear_solicitud(
        self,
        *,
        paciente: models.Pacientes,
        medico: models.Medicos,
        fecha_solicitud: datetime,
    ) -> models.Lista_Espera:
        entrada = models.Lista_Espera(
            id_paciente=paciente.id,
            id_medico=medico.id,
            prioridad=1,
            fecha_solicitud=fecha_solicitud,
            estado=EstadoEspera.PENDIENTE.value,
        )
        self.session.add(entrada)
        await self.session.flush()
        return entrada

    async def _preparar_escenario(
        self,
        *,
        sufijo: str,
        fecha_cita: datetime,
        especialidad: str = "Medicina General",
    ) -> dict[str, object]:
        medico = await self._crear_medico(
            sufijo=f"{sufijo}-medico",
            especialidad=especialidad,
        )
        paciente_titular = await self._crear_paciente(f"{sufijo}-titular")
        cupo = await self._crear_cupo(
            medico=medico,
            fecha_cita=fecha_cita,
        )
        cita = await self._crear_cita(cupo=cupo, paciente=paciente_titular)
        paciente_espera = await self._crear_paciente(f"{sufijo}-espera")
        entrada = await self._crear_solicitud(
            paciente=paciente_espera,
            medico=medico,
            fecha_solicitud=datetime.now() - timedelta(hours=1),
        )
        await self.session.commit()
        return {
            "medico": medico,
            "paciente_titular": paciente_titular,
            "cupo": cupo,
            "cita": cita,
            "paciente_espera": paciente_espera,
            "entrada": entrada,
        }

    async def test_fifo_elige_la_solicitud_mas_antigua(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="fifo",
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        medico = escenario["medico"]
        cupo = escenario["cupo"]
        cita = escenario["cita"]
        await self.session.delete(escenario["entrada"])

        pacientes = [
            await self._crear_paciente("fifo-1"),
            await self._crear_paciente("fifo-2"),
        ]
        entradas = []
        for indice, paciente in enumerate(pacientes, start=1):
            entradas.append(
                await self._crear_solicitud(
                    paciente=paciente,
                    medico=medico,
                    fecha_solicitud=datetime.now()
                    - timedelta(hours=3 - indice),
                )
            )
        await self.session.commit()

        _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)

        self.assertIsNotNone(oferta)
        self.assertEqual(oferta["id_lista_espera"], entradas[0].id)
        await self.session.refresh(entradas[0])
        await self.session.refresh(entradas[1])
        await self.session.refresh(cupo)
        self.assertEqual(entradas[0].estado, EstadoEspera.OFRECIDA.value)
        self.assertEqual(entradas[1].estado, EstadoEspera.PENDIENTE.value)
        self.assertEqual(cupo.estado, EstadoCupo.RESERVADO.value)

    async def test_otra_especialidad_no_compete(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="especialidad",
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        medico = escenario["medico"]
        cita = escenario["cita"]
        await self.session.delete(escenario["entrada"])

        medico_cardiologia = await self._crear_medico(
            sufijo="cardio",
            especialidad="Cardiologia",
        )
        paciente_cardio = await self._crear_paciente("cardio")
        solicitud_cardio = await self._crear_solicitud(
            paciente=paciente_cardio,
            medico=medico_cardiologia,
            fecha_solicitud=datetime.now() - timedelta(hours=5),
        )
        paciente_general = await self._crear_paciente("general")
        solicitud_general = await self._crear_solicitud(
            paciente=paciente_general,
            medico=medico,
            fecha_solicitud=datetime.now() - timedelta(hours=1),
        )
        await self.session.commit()

        _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)

        self.assertIsNotNone(oferta)
        self.assertEqual(oferta["id_lista_espera"], solicitud_general.id)
        await self.session.refresh(solicitud_cardio)
        await self.session.refresh(solicitud_general)
        self.assertEqual(solicitud_cardio.estado, EstadoEspera.PENDIENTE.value)
        self.assertEqual(solicitud_general.estado, EstadoEspera.OFRECIDA.value)

    async def test_mas_de_48_horas_otorga_plazo_de_48_horas(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="mas48",
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        cita = escenario["cita"]

        antes = datetime.now()
        _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)
        despues = datetime.now()

        self.assertIsNotNone(oferta)
        expiracion = oferta["fecha_expiracion"]
        self.assertGreaterEqual(expiracion, antes + timedelta(hours=48, seconds=-1))
        self.assertLessEqual(expiracion, despues + timedelta(hours=48, seconds=1))

    async def test_menos_de_48_horas_invalida_el_plazo(self) -> None:
        fecha_cita = datetime.now() + timedelta(hours=12)
        escenario = await self._preparar_escenario(
            sufijo="menos48",
            fecha_cita=fecha_cita,
        )
        cita = escenario["cita"]

        antes = datetime.now()
        _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)
        despues = datetime.now()

        self.assertIsNotNone(oferta)
        expiracion = oferta["fecha_expiracion"]
        self.assertGreaterEqual(expiracion, fecha_cita - timedelta(seconds=1))
        self.assertLessEqual(expiracion, fecha_cita + timedelta(seconds=1))
        self.assertLess(expiracion, antes + timedelta(hours=48))
        self.assertGreaterEqual(expiracion, despues - timedelta(seconds=1))

    async def test_cola_vacia_libera_el_cupo(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="vacia",
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        cita = escenario["cita"]
        cupo = escenario["cupo"]
        entrada = escenario["entrada"]

        await self.session.delete(entrada)
        await self.session.commit()

        cita_actualizada, oferta = await CitasRepository(
            self.session
        ).cancelar_cita(cita.id)

        self.assertIsNone(oferta)
        await self.session.refresh(cita_actualizada)
        await self.session.refresh(cupo)
        self.assertEqual(cita_actualizada.estado, EstadoCita.CANCELADA.value)
        self.assertEqual(cupo.estado, EstadoCupo.DISPONIBLE.value)

    async def test_cita_vencida_registra_urgencia_sin_oferta(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="urgencia",
            fecha_cita=datetime.now() - timedelta(days=1),
        )
        cita = escenario["cita"]
        cupo = escenario["cupo"]
        entrada = escenario["entrada"]

        with self.assertLogs("apiClinica.reasignacion", level="WARNING") as logs:
            _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)

        self.assertIsNone(oferta)
        self.assertIn("cita_id=", logs.output[0])
        self.assertIn("cupo_id=", logs.output[0])
        self.assertIn("medico_id=", logs.output[0])
        await self.session.refresh(entrada)
        await self.session.refresh(cupo)
        self.assertEqual(entrada.estado, EstadoEspera.PENDIENTE.value)
        self.assertEqual(cupo.estado, EstadoCupo.DISPONIBLE.value)

    async def test_procesar_cupos_disponibles_ofrece_fifo(self) -> None:
        medico = await self._crear_medico(
            sufijo="automatico-medico",
            especialidad="Medicina General",
        )
        cupo = await self._crear_cupo(
            medico=medico,
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        paciente_1 = await self._crear_paciente("automatico-1")
        solicitud_1 = await self._crear_solicitud(
            paciente=paciente_1,
            medico=medico,
            fecha_solicitud=datetime.now() - timedelta(hours=2),
        )
        paciente_2 = await self._crear_paciente("automatico-2")
        solicitud_2 = await self._crear_solicitud(
            paciente=paciente_2,
            medico=medico,
            fecha_solicitud=datetime.now() - timedelta(hours=1),
        )
        await self.session.commit()

        ofertas = await ReasignacionService(
            self.session
        ).procesar_cupos_disponibles()

        self.assertEqual(ofertas, 1)
        await self.session.refresh(solicitud_1)
        await self.session.refresh(solicitud_2)
        await self.session.refresh(cupo)
        self.assertEqual(solicitud_1.estado, EstadoEspera.OFRECIDA.value)
        self.assertEqual(solicitud_2.estado, EstadoEspera.PENDIENTE.value)
        self.assertEqual(cupo.estado, EstadoCupo.RESERVADO.value)

    async def test_expirar_oferta_reasigna_al_siguiente(self) -> None:
        escenario = await self._preparar_escenario(
            sufijo="expiracion",
            fecha_cita=datetime.now() + timedelta(days=4),
        )
        cita = escenario["cita"]
        cupo = escenario["cupo"]
        entrada_1 = escenario["entrada"]

        _, oferta = await CitasRepository(self.session).cancelar_cita(cita.id)
        self.assertIsNotNone(oferta)
        await self.session.refresh(entrada_1)
        entrada_1.fecha_expiracion = datetime.now() - timedelta(minutes=1)

        paciente_2 = await self._crear_paciente("expiracion-2")
        entrada_2 = await self._crear_solicitud(
            paciente=paciente_2,
            medico=escenario["medico"],
            fecha_solicitud=datetime.now(),
        )
        await self.session.commit()

        expiradas, nuevas = await ReasignacionService(
            self.session
        ).expirar_ofertas()

        self.assertEqual((expiradas, nuevas), (1, 1))
        await self.session.refresh(entrada_1)
        await self.session.refresh(entrada_2)
        await self.session.refresh(cupo)
        self.assertEqual(entrada_1.estado, EstadoEspera.EXPIRADA.value)
        self.assertEqual(entrada_2.estado, EstadoEspera.OFRECIDA.value)
        self.assertEqual(entrada_2.id_cupo_ofrecido, cupo.id)
        self.assertEqual(cupo.estado, EstadoCupo.RESERVADO.value)

    async def test_paciente_y_admin_obtienen_el_mismo_resultado(self) -> None:
        futuro = datetime.now() + timedelta(days=4)
        escenario_paciente = await self._preparar_escenario(
            sufijo="paridad-paciente",
            fecha_cita=futuro,
        )
        escenario_admin = await self._preparar_escenario(
            sufijo="paridad-admin",
            fecha_cita=futuro,
        )
        paciente = escenario_paciente["paciente_titular"]
        usuario_paciente = await self.session.get(
            models.Usuarios, paciente.id_usuario
        )
        actor_paciente = UsuarioAutenticado(
            id=usuario_paciente.id,
            id_rol=usuario_paciente.id_rol,
            rol="paciente",
            numero_documento=usuario_paciente.numero_documento,
            email=usuario_paciente.email,
            is_active=True,
            id_paciente=paciente.id,
        )
        usuario_admin = await self._crear_usuario(
            rol="administrador",
            email="admin@test.local",
        )
        actor_admin = UsuarioAutenticado(
            id=usuario_admin.id,
            id_rol=usuario_admin.id_rol,
            rol="administrador",
            numero_documento=usuario_admin.numero_documento,
            email=usuario_admin.email,
            is_active=True,
        )
        await self.session.commit()

        respuesta_paciente = await cancelar_cita(
            id_cita=escenario_paciente["cita"].id,
            repository=CitasRepository(self.session),
            usuario_actual=actor_paciente,
        )
        respuesta_admin = await cancelar_cita(
            id_cita=escenario_admin["cita"].id,
            repository=CitasRepository(self.session),
            usuario_actual=actor_admin,
        )

        for respuesta, escenario in (
            (respuesta_paciente, escenario_paciente),
            (respuesta_admin, escenario_admin),
        ):
            self.assertEqual(
                respuesta["cita"].estado,
                EstadoCita.CANCELADA.value,
            )
            self.assertIsNotNone(respuesta["oferta"])
            await self.session.refresh(escenario["cupo"])
            await self.session.refresh(escenario["entrada"])
            self.assertEqual(
                escenario["cupo"].estado,
                EstadoCupo.RESERVADO.value,
            )
            self.assertEqual(
                escenario["entrada"].estado,
                EstadoEspera.OFRECIDA.value,
            )

        self.assertEqual(
            respuesta_paciente["oferta"]["fecha_cupo"],
            respuesta_admin["oferta"]["fecha_cupo"],
        )
        self.assertEqual(
            respuesta_paciente["oferta"]["hora_cupo"],
            respuesta_admin["oferta"]["hora_cupo"],
        )
