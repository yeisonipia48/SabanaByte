"""Pruebas de las reglas principales del sistema de citas médicas."""

from __future__ import annotations

import unittest
from datetime import date, datetime, time, timedelta

from models import EstadoCita, Persona, TipoAfiliacion
from services import (
    Clinica,
    ConflictoHorarioError,
    DatosInvalidosError,
    EstadoCitaInvalidoError,
    RecursoNoEncontradoError,
)


class TestSistemaCitas(unittest.TestCase):
    """Verifica registros, disponibilidad, citas y validaciones."""

    def setUp(self) -> None:
        """Crea un escenario base con un médico, un paciente y una agenda."""
        self.clinica = Clinica()
        self.consultorio = self.clinica.registrar_consultorio(
            "Consultorio 1",
            "Piso 1",
        )
        self.medico = self.clinica.registrar_medico(
            "Laura Albarracín",
            "900123456",
            "3101234567",
            "laura@example.com",
            "Medicina General",
            "RM-12345",
            80000.0,
        )
        self.paciente = self.clinica.registrar_paciente(
            "Ana María Gómez",
            "1023456789",
            "3001234567",
            "ana@example.com",
            date(1994, 8, 17),
            "Nueva EPS",
            TipoAfiliacion.CONTRIBUTIVO,
        )
        self.manana = date.today() + timedelta(days=1)
        self.agenda = self.clinica.registrar_agenda(
            self.medico.id_persona,
            self.consultorio.id_consultorio,
            self.manana,
            time(8, 0),
            time(11, 0),
            30,
        )
        self.hora = datetime.combine(self.manana, time(8, 0))

    def test_persona_es_abstracta(self) -> None:
        """La clase Persona no debe poder instanciarse directamente."""
        with self.assertRaises(TypeError):
            Persona(1, "Nombre", "12345", "3001234567", "a@b.com")

    def test_agendar_cita_y_generar_resumen(self) -> None:
        """Una cita válida debe calcular tarifas y aparecer en los listados."""
        cita = self.clinica.agendar_cita(
            self.paciente.id_persona,
            self.medico.id_persona,
            self.hora,
            "Control de presión arterial",
        )

        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)
        self.assertEqual(cita.valor_consulta, 80000.0)
        self.assertEqual(cita.copago, 16000.0)
        self.assertEqual(cita.valor_neto, 64000.0)
        self.assertIn("COMPROBANTE DE CITA MÉDICA", cita.resumen())
        self.assertEqual(
            len(self.clinica.listar_citas_por_paciente(self.paciente.id_persona)),
            1,
        )
        self.assertEqual(
            len(self.clinica.listar_citas_por_medico(self.medico.id_persona)),
            1,
        )
        self.assertEqual(len(self.clinica.listar_citas_por_fecha(self.manana)), 1)

    def test_no_permite_doble_reserva_del_mismo_medico(self) -> None:
        """Un médico no puede tener dos citas activas en la misma franja."""
        self.clinica.agendar_cita(
            self.paciente.id_persona,
            self.medico.id_persona,
            self.hora,
            "Primera consulta",
        )
        with self.assertRaises(ConflictoHorarioError):
            self.clinica.agendar_cita(
                self.paciente.id_persona,
                self.medico.id_persona,
                self.hora,
                "Segunda consulta",
            )

    def test_cancelar_libera_la_franja(self) -> None:
        """Al cancelar una cita, su franja debe volver a estar disponible."""
        cita = self.clinica.agendar_cita(
            self.paciente.id_persona,
            self.medico.id_persona,
            self.hora,
            "Control general",
        )
        self.assertNotIn(
            self.hora,
            self.clinica.obtener_disponibilidad(self.medico.id_persona, self.manana),
        )

        self.clinica.cancelar_cita(cita.id_cita)

        self.assertFalse(cita.esta_activa)
        self.assertEqual(cita.estado, EstadoCita.CANCELADA)
        self.assertIn(
            self.hora,
            self.clinica.obtener_disponibilidad(self.medico.id_persona, self.manana),
        )
        with self.assertRaises(EstadoCitaInvalidoError):
            self.clinica.cancelar_cita(cita.id_cita)

    def test_reprogramar_cita_actualiza_agenda_y_estado(self) -> None:
        """La reprogramación debe mover la cita y liberar la franja anterior."""
        cita = self.clinica.agendar_cita(
            self.paciente.id_persona,
            self.medico.id_persona,
            self.hora,
            "Control general",
        )
        nueva_hora = datetime.combine(self.manana, time(9, 0))

        cita = self.clinica.reprogramar_cita(cita.id_cita, nueva_hora)

        self.assertEqual(cita.fecha_hora, nueva_hora)
        self.assertEqual(cita.reprogramaciones, 1)
        self.assertEqual(cita.estado, EstadoCita.PENDIENTE)
        disponibles = self.clinica.obtener_disponibilidad(
            self.medico.id_persona,
            self.manana,
        )
        self.assertIn(self.hora, disponibles)
        self.assertNotIn(nueva_hora, disponibles)

    def test_paciente_no_puede_tener_citas_cruzadas(self) -> None:
        """Un paciente no puede tener dos citas que se solapen en el tiempo."""
        otro_consultorio = self.clinica.registrar_consultorio(
            "Consultorio 2",
            "Piso 2",
        )
        otro_medico = self.clinica.registrar_medico(
            "Carlos Rodríguez",
            "901234567",
            "3112345678",
            "carlos@example.com",
            "Cardiología",
            "RM-54321",
            150000.0,
        )
        self.clinica.registrar_agenda(
            otro_medico.id_persona,
            otro_consultorio.id_consultorio,
            self.manana,
            time(8, 0),
            time(10, 0),
            30,
        )

        self.clinica.agendar_cita(
            self.paciente.id_persona,
            otro_medico.id_persona,
            self.hora,
            "Consulta de cardiología",
        )
        with self.assertRaises(ConflictoHorarioError):
            self.clinica.agendar_cita(
                self.paciente.id_persona,
                self.medico.id_persona,
                self.hora,
                "Consulta de medicina general",
            )

    def test_registrar_agenda_solapada_falla(self) -> None:
        """No se deben registrar agendas que se crucen para el mismo médico."""
        with self.assertRaises(ConflictoHorarioError):
            self.clinica.registrar_agenda(
                self.medico.id_persona,
                self.consultorio.id_consultorio,
                self.manana,
                time(10, 0),
                time(12, 0),
                30,
            )

    def test_recurso_inexistente(self) -> None:
        """Los identificadores inexistentes deben generar un error controlado."""
        with self.assertRaises(RecursoNoEncontradoError):
            self.clinica.buscar_paciente(999)
        with self.assertRaises(RecursoNoEncontradoError):
            self.clinica.agendar_cita(
                999,
                self.medico.id_persona,
                self.hora,
                "Consulta inexistente",
            )

    def test_fecha_pasada_no_es_valida(self) -> None:
        """No se pueden agendar citas en el pasado."""
        ayer = datetime.combine(date.today() - timedelta(days=1), time(8, 0))
        with self.assertRaises(DatosInvalidosError):
            self.clinica.agendar_cita(
                self.paciente.id_persona,
                self.medico.id_persona,
                ayer,
                "Consulta en el pasado",
            )

    def test_documento_duplicado_falla(self) -> None:
        """Un documento no puede repetirse entre pacientes y médicos."""
        with self.assertRaises(DatosInvalidosError):
            self.clinica.registrar_medico(
                "Otro Médico",
                self.paciente.documento,
                "3123456789",
                "otro@example.com",
                "Pediatría",
                "RM-99999",
                100000.0,
            )

    def test_validaciones_de_datos(self) -> None:
        """Los datos vacíos, futuros o negativos deben ser rechazados."""
        with self.assertRaises(DatosInvalidosError):
            self.clinica.registrar_paciente(
                "",
                "1056789012",
                "3001234567",
                "vacio@example.com",
                date(1990, 1, 1),
                "EPS",
                TipoAfiliacion.SUBSIDIADO,
            )
        with self.assertRaises(DatosInvalidosError):
            self.clinica.registrar_paciente(
                "Paciente Futuro",
                "1067890123",
                "3001234567",
                "futuro@example.com",
                date.today() + timedelta(days=1),
                "EPS",
                TipoAfiliacion.SUBSIDIADO,
            )
        with self.assertRaises(DatosInvalidosError):
            self.clinica.registrar_medico(
                "Médico Inválido",
                "907654321",
                "3101234567",
                "invalido@example.com",
                "Medicina General",
                "RM-00001",
                -1.0,
            )

    def test_disponibilidad_inicial(self) -> None:
        """La agenda de 8:00 a 11:00 con franjas de 30 minutos genera 6 cupos."""
        disponibles = self.clinica.obtener_disponibilidad(
            self.medico.id_persona,
            self.manana,
        )
        self.assertEqual(len(disponibles), 6)
        self.assertEqual(disponibles[0], self.hora)


if __name__ == "__main__":
    unittest.main()
