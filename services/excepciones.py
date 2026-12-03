"""Excepciones de negocio del sistema de citas médicas."""

from __future__ import annotations


class SistemaCitasError(Exception):
    """Excepción base para los errores controlados del sistema."""


class DatosInvalidosError(SistemaCitasError, ValueError):
    """Se produce cuando un dato no cumple una validación de negocio."""


class RecursoNoEncontradoError(SistemaCitasError, LookupError):
    """Se produce cuando un identificador no existe en el sistema."""


class HorarioNoDisponibleError(SistemaCitasError):
    """Se produce cuando no existe una franja disponible para agendar."""


class ConflictoHorarioError(HorarioNoDisponibleError):
    """Se produce cuando dos citas o agendas se cruzan en el tiempo."""


class EstadoCitaInvalidoError(SistemaCitasError):
    """Se produce cuando una cita no permite la operación solicitada."""
