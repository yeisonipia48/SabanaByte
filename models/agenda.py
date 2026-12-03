"""Modelo de agenda médica y generación de franjas horarias."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from models.consultorio import Consultorio
from models.medico import Medico


class Agenda:
    """Disponibilidad de un médico en un consultorio para una fecha.

    La agenda define un rango horario y la duración de cada cita. A partir de
    esos datos se generan las franjas exactas que pueden reservarse.
    """

    def __init__(
        self,
        id_agenda: int,
        medico: Medico,
        consultorio: Consultorio,
        fecha: date,
        hora_inicio: time,
        hora_fin: time,
        duracion_minutos: int,
    ) -> None:
        """Crea una agenda validando sus relaciones y su rango horario.

        Args:
            id_agenda: Identificador único.
            medico: Médico que atenderá la agenda.
            consultorio: Consultorio asignado.
            fecha: Fecha de atención.
            hora_inicio: Hora de inicio de la jornada.
            hora_fin: Hora de finalización de la jornada.
            duracion_minutos: Duración de cada cita en minutos.

        Raises:
            ValueError: Si las relaciones, la fecha o el rango no son válidos.
        """
        if (
            isinstance(id_agenda, bool)
            or not isinstance(id_agenda, int)
            or id_agenda <= 0
        ):
            raise ValueError("El identificador de la agenda debe ser positivo.")
        if not isinstance(medico, Medico):
            raise ValueError("La agenda debe estar asociada a un médico válido.")
        if not isinstance(consultorio, Consultorio):
            raise ValueError("La agenda debe tener un consultorio válido.")
        if not isinstance(fecha, date):
            raise ValueError("La fecha de la agenda no es válida.")
        if not isinstance(hora_inicio, time) or not isinstance(hora_fin, time):
            raise ValueError("Las horas de la agenda no son válidas.")
        if hora_fin <= hora_inicio:
            raise ValueError("La hora final debe ser mayor que la hora inicial.")
        if (
            isinstance(duracion_minutos, bool)
            or not isinstance(duracion_minutos, int)
            or duracion_minutos <= 0
        ):
            raise ValueError("La duración de la cita debe ser un entero positivo.")

        inicio = datetime.combine(fecha, hora_inicio)
        fin = datetime.combine(fecha, hora_fin)
        if fin - inicio < timedelta(minutes=duracion_minutos):
            raise ValueError(
                "El rango horario no alcanza para una cita completa."
            )

        self.__id_agenda = id_agenda
        self.__medico = medico
        self.__consultorio = consultorio
        self.__fecha = fecha
        self.__hora_inicio = hora_inicio
        self.__hora_fin = hora_fin
        self.__duracion_minutos = duracion_minutos

    @property
    def id_agenda(self) -> int:
        """Devuelve el identificador de la agenda."""
        return self.__id_agenda

    @property
    def medico(self) -> Medico:
        """Devuelve el médico asignado."""
        return self.__medico

    @property
    def consultorio(self) -> Consultorio:
        """Devuelve el consultorio asignado."""
        return self.__consultorio

    @property
    def fecha(self) -> date:
        """Devuelve la fecha de la agenda."""
        return self.__fecha

    @property
    def hora_inicio(self) -> time:
        """Devuelve la hora inicial de la jornada."""
        return self.__hora_inicio

    @property
    def hora_fin(self) -> time:
        """Devuelve la hora final de la jornada."""
        return self.__hora_fin

    @property
    def duracion_minutos(self) -> int:
        """Devuelve la duración de cada cita."""
        return self.__duracion_minutos

    @property
    def fecha_hora_inicio(self) -> datetime:
        """Devuelve el inicio de la jornada como fecha y hora."""
        return datetime.combine(self.__fecha, self.__hora_inicio)

    @property
    def fecha_hora_fin(self) -> datetime:
        """Devuelve el fin de la jornada como fecha y hora."""
        return datetime.combine(self.__fecha, self.__hora_fin)

    def franjas(self) -> list[datetime]:
        """Genera todas las franjas horarias reservables de la agenda.

        Returns:
            Una lista ordenada de fechas y horas de inicio de cada franja.
        """
        duracion = timedelta(minutes=self.__duracion_minutos)
        actual = self.fecha_hora_inicio
        franjas: list[datetime] = []
        while actual + duracion <= self.fecha_hora_fin:
            franjas.append(actual)
            actual += duracion
        return franjas

    def contiene(self, fecha_hora: datetime) -> bool:
        """Indica si una fecha y hora corresponde a una franja de la agenda."""
        if not isinstance(fecha_hora, datetime):
            return False
        return fecha_hora in self.franjas()

    def mostrar_informacion(self) -> str:
        """Devuelve una descripción legible de la agenda."""
        return (
            f"Agenda #{self.id_agenda}: {self.medico.nombre} | "
            f"Especialidad: {self.medico.especialidad} | "
            f"{self.consultorio.nombre} ({self.consultorio.ubicacion}) | "
            f"{self.fecha:%d/%m/%Y} de {self.hora_inicio:%H:%M} a "
            f"{self.hora_fin:%H:%M} | Franjas de {self.duracion_minutos} min"
        )

    def __str__(self) -> str:
        """Representa la agenda mediante su descripción."""
        return self.mostrar_informacion()
