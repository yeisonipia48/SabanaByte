"""Reglas y servicio único de reasignación por lista de espera.

El servicio concentra la selección FIFO, el filtro por especialidad, la regla
de las 48 horas y la transición de estados de las ofertas. Los repositorios
siguen siendo los dueños de las transacciones y de los bloqueos ``FOR UPDATE``;
este módulo solo opera sobre la sesión que recibe.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from alembicApi import models
from estados import (
    ESTADOS_CITA_ACTIVOS,
    EstadoAgenda,
    EstadoCita,
    EstadoCupo,
    EstadoEspera,
)

HORAS_CONFIRMACION_OFERTA = 48

logger = logging.getLogger("apiClinica.reasignacion")


class ModoReasignacion(StrEnum):
    """Resultado interno de una liberación; no se persiste en la base de datos."""

    PROGRAMADA = "programada"
    INMEDIATA = "inmediata"
    URGENCIA = "urgencia"
    LIBERADA = "liberada"


@dataclass(frozen=True)
class DecisionPlazo:
    modo: ModoReasignacion
    fecha_expiracion: datetime | None


@dataclass(frozen=True)
class ResultadoReasignacion:
    modo: ModoReasignacion
    oferta: dict[str, Any] | None = None
    fecha_expiracion: datetime | None = None


def calcular_ventana_reasignacion(
    fecha_cita: datetime,
    ahora: datetime | None = None,
) -> DecisionPlazo:
    """Calcula el modo y el vencimiento de la oferta.

    - Más de 48 horas: el paciente tiene 48 horas para confirmar.
    - 48 horas o menos, con la cita aún futura: se invalida el plazo de 48
      horas y la oferta vence en la hora de la cita.
    - Cita ya vencida: no se genera oferta; queda para gestión de urgencia.
    """
    ahora = ahora or datetime.now()
    limite_48h = ahora + timedelta(hours=HORAS_CONFIRMACION_OFERTA)

    if fecha_cita <= ahora:
        return DecisionPlazo(ModoReasignacion.URGENCIA, None)
    if fecha_cita > limite_48h:
        return DecisionPlazo(ModoReasignacion.PROGRAMADA, limite_48h)
    return DecisionPlazo(ModoReasignacion.INMEDIATA, fecha_cita)


def crear_notificacion(
    session: AsyncSession,
    *,
    id_paciente: int,
    asunto: str,
    mensaje: str,
    tipo: str,
    id_lista_espera: int | None = None,
    email: str | None = None,
) -> None:
    """Agrega las notificaciones de app y correo sin enviar el correo aún."""
    session.add(
        models.Notificaciones(
            id_paciente=id_paciente,
            id_lista_espera=id_lista_espera,
            tipo=tipo,
            canal="app",
            destinatario=None,
            asunto=asunto,
            mensaje=mensaje,
            estado="entregada",
            fecha_envio=datetime.now(),
            leida=False,
        )
    )
    if email:
        session.add(
            models.Notificaciones(
                id_paciente=id_paciente,
                id_lista_espera=id_lista_espera,
                tipo=tipo,
                canal="email",
                destinatario=email,
                asunto=asunto,
                mensaje=mensaje,
                estado="pendiente",
                leida=True,
            )
        )


async def paciente_tiene_cita_activa(
    session: AsyncSession,
    id_paciente: int,
    fecha: date,
) -> bool:
    """Indica si el paciente ya tiene una cita activa para esa fecha."""
    query = (
        select(func.count(models.Citas.id))
        .select_from(models.Citas)
        .join(models.Cupos, models.Citas.id_cupo == models.Cupos.id)
        .where(
            models.Citas.id_paciente == id_paciente,
            models.Citas.estado.in_(ESTADOS_CITA_ACTIVOS),
            models.Cupos.fecha_cupo == fecha,
        )
    )
    return bool(await session.scalar(query))


class ReasignacionService:
    """Servicio único para liberar cupos y ofrecerlos a la lista de espera."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def reasignar_cupo(
        self,
        cupo: models.Cupos,
        *,
        ahora: datetime | None = None,
        id_cita: int | None = None,
    ) -> ResultadoReasignacion:
        """Ofrece un cupo disponible al primer candidato FIFO compatible."""
        if cupo.estado != EstadoCupo.DISPONIBLE.value:
            return ResultadoReasignacion(ModoReasignacion.LIBERADA)

        ahora = ahora or datetime.now()
        fecha_cita = datetime.combine(cupo.fecha_cupo, cupo.hora_cupo)
        decision = calcular_ventana_reasignacion(fecha_cita, ahora)
        agenda = await self.session.get(models.Agenda_Medicas, cupo.id_agenda_medica)

        if decision.modo is ModoReasignacion.URGENCIA:
            logger.warning(
                "Cupo vencido sin reasignación: "
                "cita_id=%s cupo_id=%s medico_id=%s fecha_cita=%s",
                id_cita,
                cupo.id,
                agenda.id_medico if agenda else None,
                fecha_cita.isoformat(),
            )
            return ResultadoReasignacion(ModoReasignacion.URGENCIA)

        if not agenda or agenda.estado != EstadoAgenda.ACTIVO.value:
            return ResultadoReasignacion(
                ModoReasignacion.LIBERADA,
                fecha_expiracion=decision.fecha_expiracion,
            )

        medico_cupo = await self.session.get(models.Medicos, agenda.id_medico)
        if not medico_cupo:
            return ResultadoReasignacion(
                ModoReasignacion.LIBERADA,
                fecha_expiracion=decision.fecha_expiracion,
            )

        especialidad_cupo = medico_cupo.especialidad.strip().lower()
        candidatos = (
            await self.session.scalars(
                select(models.Lista_Espera)
                .join(
                    models.Medicos,
                    models.Lista_Espera.id_medico == models.Medicos.id,
                )
                .where(
                    models.Lista_Espera.estado == EstadoEspera.PENDIENTE.value,
                    func.lower(func.trim(models.Medicos.especialidad))
                    == especialidad_cupo,
                )
                .order_by(
                    models.Lista_Espera.fecha_solicitud.asc(),
                    models.Lista_Espera.id.asc(),
                )
                .with_for_update(of=models.Lista_Espera)
            )
        ).all()

        for candidato in candidatos:
            if await paciente_tiene_cita_activa(
                self.session, candidato.id_paciente, cupo.fecha_cupo
            ):
                continue

            candidato.estado = EstadoEspera.OFRECIDA.value
            candidato.id_cupo_ofrecido = cupo.id
            candidato.fecha_oferta = ahora
            candidato.fecha_expiracion = decision.fecha_expiracion
            cupo.estado = EstadoCupo.RESERVADO.value

            paciente = await self.session.get(
                models.Pacientes, candidato.id_paciente
            )
            await self.session.flush()

            if paciente:
                usuario = await self.session.get(
                    models.Usuarios, paciente.id_usuario
                )
                email = usuario.email if usuario else None
                crear_notificacion(
                    self.session,
                    id_paciente=candidato.id_paciente,
                    id_lista_espera=candidato.id,
                    asunto=f"Cupo disponible de {medico_cupo.especialidad}",
                    mensaje=(
                        f"Se liberó un cupo para el {cupo.fecha_cupo.isoformat()} "
                        f"a las {cupo.hora_cupo.strftime('%H:%M')}. "
                        f"Tienes plazo máximo hasta "
                        f"{decision.fecha_expiracion.strftime('%Y-%m-%d %H:%M')} "
                        f"para confirmarlo."
                    ),
                    tipo="oferta",
                    email=email,
                )

            return ResultadoReasignacion(
                decision.modo,
                {
                    "id_lista_espera": candidato.id,
                    "id_paciente": candidato.id_paciente,
                    "paciente": (
                        f"{paciente.nombres} {paciente.apellidos}"
                        if paciente
                        else ""
                    ),
                    "id_cupo": cupo.id,
                    "id_medico": agenda.id_medico,
                    "medico": (
                        f"{medico_cupo.apellidos} {medico_cupo.nombres}"
                        if medico_cupo
                        else ""
                    ),
                    "fecha_cupo": cupo.fecha_cupo,
                    "hora_cupo": cupo.hora_cupo,
                    "fecha_expiracion": candidato.fecha_expiracion,
                },
                decision.fecha_expiracion,
            )

        return ResultadoReasignacion(
            ModoReasignacion.LIBERADA,
            fecha_expiracion=decision.fecha_expiracion,
        )

    async def liberar_cupo(
        self,
        cupo: models.Cupos,
        *,
        ahora: datetime | None = None,
        id_cita: int | None = None,
    ) -> ResultadoReasignacion:
        """Marca el cupo como disponible y lo reasigna si hay candidatos."""
        cupo.estado = EstadoCupo.DISPONIBLE.value
        return await self.reasignar_cupo(cupo, ahora=ahora, id_cita=id_cita)

    async def liberar_oferta(
        self,
        entrada: models.Lista_Espera,
        nuevo_estado: str,
        *,
        ahora: datetime | None = None,
    ) -> ResultadoReasignacion:
        """Cierra una oferta y reasigna su cupo cuando estaba reservado."""
        entrada.estado = nuevo_estado
        if not entrada.id_cupo_ofrecido:
            return ResultadoReasignacion(ModoReasignacion.LIBERADA)

        cupo = await self.session.get(
            models.Cupos,
            entrada.id_cupo_ofrecido,
            with_for_update=True,
        )
        if not cupo or cupo.estado != EstadoCupo.RESERVADO.value:
            return ResultadoReasignacion(ModoReasignacion.LIBERADA)

        return await self.liberar_cupo(cupo, ahora=ahora)

    async def _cerrar_cita(
        self,
        cita: models.Citas,
        nuevo_estado: str,
        *,
        ahora: datetime | None = None,
    ) -> ResultadoReasignacion:
        cita.estado = nuevo_estado
        cupo = await self.session.get(
            models.Cupos,
            cita.id_cupo,
            with_for_update=True,
        )
        if not cupo:
            return ResultadoReasignacion(ModoReasignacion.LIBERADA)
        return await self.liberar_cupo(cupo, ahora=ahora, id_cita=cita.id)

    async def cancelar_cita(
        self,
        cita: models.Citas,
        *,
        ahora: datetime | None = None,
    ) -> ResultadoReasignacion:
        """Cancela la cita, libera su cupo y reasigna al siguiente FIFO."""
        return await self._cerrar_cita(
            cita,
            EstadoCita.CANCELADA.value,
            ahora=ahora,
        )

    async def registrar_no_asistencia(
        self,
        cita: models.Citas,
        *,
        ahora: datetime | None = None,
    ) -> ResultadoReasignacion:
        """Registra la inasistencia y reasigna el cupo liberado."""
        return await self._cerrar_cita(
            cita,
            EstadoCita.NO_ASISTIO.value,
            ahora=ahora,
        )

    async def _buscar_cupos_disponibles(
        self,
        id_medico: int | None = None,
        limite: int = 20,
    ) -> list[models.Cupos]:
        ahora = datetime.now()
        query = (
            select(models.Cupos)
            .join(
                models.Agenda_Medicas,
                models.Cupos.id_agenda_medica == models.Agenda_Medicas.id,
            )
            .join(
                models.Medicos,
                models.Agenda_Medicas.id_medico == models.Medicos.id,
            )
            .where(
                models.Cupos.estado == EstadoCupo.DISPONIBLE.value,
                models.Agenda_Medicas.estado == EstadoAgenda.ACTIVO.value,
                or_(
                    models.Cupos.fecha_cupo > ahora.date(),
                    and_(
                        models.Cupos.fecha_cupo == ahora.date(),
                        models.Cupos.hora_cupo > ahora.time(),
                    ),
                ),
            )
        )

        if id_medico is not None:
            medico = await self.session.get(models.Medicos, id_medico)
            if not medico:
                return []
            especialidad = medico.especialidad.strip().lower()
            query = query.where(
                func.lower(func.trim(models.Medicos.especialidad)) == especialidad
            )

        query = (
            query.order_by(
                models.Cupos.fecha_cupo.asc(),
                models.Cupos.hora_cupo.asc(),
                models.Cupos.id.asc(),
            )
            .limit(limite)
            .with_for_update(of=models.Cupos, skip_locked=True)
        )
        return list((await self.session.scalars(query)).all())

    async def procesar_cupos_disponibles(
        self,
        id_medico: int | None = None,
        limite: int = 20,
        id_entrada: int | None = None,
    ) -> int:
        """Ofrece cupos disponibles a solicitudes pendientes."""
        pendientes = await self.session.scalar(
            select(func.count(models.Lista_Espera.id)).where(
                models.Lista_Espera.estado == EstadoEspera.PENDIENTE.value
            )
        )
        if not pendientes:
            return 0

        ofertas = 0
        for cupo in await self._buscar_cupos_disponibles(id_medico, limite):
            resultado = await self.reasignar_cupo(cupo)
            if not resultado.oferta:
                continue

            ofertas += 1
            pendientes -= 1
            if id_entrada is not None:
                entrada = await self.session.get(
                    models.Lista_Espera, id_entrada
                )
                if (
                    entrada
                    and entrada.estado == EstadoEspera.OFRECIDA.value
                ):
                    break
            if pendientes <= 0:
                break

        return ofertas

    async def expirar_ofertas(
        self,
        ahora: datetime | None = None,
    ) -> tuple[int, int]:
        """Expira ofertas vencidas y reasigna cada cupo liberado."""
        ahora = ahora or datetime.now()
        entradas = (
            await self.session.scalars(
                select(models.Lista_Espera)
                .where(
                    models.Lista_Espera.estado == EstadoEspera.OFRECIDA.value,
                    models.Lista_Espera.fecha_expiracion.is_not(None),
                    models.Lista_Espera.fecha_expiracion < ahora,
                )
                .with_for_update(skip_locked=True)
            )
        ).all()

        expiradas = 0
        nuevas = 0
        for entrada in entradas:
            resultado = await self.liberar_oferta(
                entrada,
                EstadoEspera.EXPIRADA.value,
                ahora=ahora,
            )
            if resultado.oferta:
                nuevas += 1
            expiradas += 1

        return expiradas, nuevas
