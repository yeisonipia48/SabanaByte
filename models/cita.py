"""Modelo de cita médica, sus estados y su comprobante de atención."""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import Enum

from models.agenda import Agenda
from models.medico import Medico
from models.paciente import Paciente


class EstadoCita(Enum):
    """Estados de una cita alineados con el dominio de SabanaByte."""

    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    ATENDIDA = "atendida"
    CANCELADA = "cancelada"
    NO_ASISTIO = "no_asistio"


ESTADOS_ACTIVOS = frozenset({EstadoCita.PENDIENTE, EstadoCita.CONFIRMADA})


def _formatear_moneda(valor: float) -> str:
    """Formatea un monto como pesos colombianos sin decimales."""
    return "$ " + f"{valor:,.0f}".replace(",", ".")


class CitaMedica:
    """Representa la reserva de una franja de atención médica.

    Relaciona un paciente, un médico y una agenda concreta. La cita controla
    su propio estado y expone operaciones para cancelarse o reprogramarse.
    """

    def __init__(
        self,
        id_cita: int,
        paciente: Paciente,
        medico: Medico,
        agenda: Agenda,
        fecha_hora: datetime,
        motivo: str,
    ) -> None:
        """Crea una cita validando sus relaciones, horario y motivo.

        Args:
            id_cita: Identificador único.
            paciente: Paciente que reserva la cita.
            medico: Médico que atenderá la cita.
            agenda: Agenda a la que pertenece la franja.
            fecha_hora: Fecha y hora exacta de la cita.
            motivo: Motivo de consulta.

        Raises:
            ValueError: Si los datos o la franja no son válidos.
        """
        if isinstance(id_cita, bool) or not isinstance(id_cita, int) or id_cita <= 0:
            raise ValueError("El identificador de la cita debe ser positivo.")
        if not isinstance(paciente, Paciente):
            raise ValueError("La cita debe tener un paciente válido.")
        if not isinstance(medico, Medico):
            raise ValueError("La cita debe tener un médico válido.")
        if not isinstance(agenda, Agenda):
            raise ValueError("La cita debe tener una agenda válida.")
        if agenda.medico.id_persona != medico.id_persona:
            raise ValueError("La agenda no pertenece al médico de la cita.")
        if not isinstance(fecha_hora, datetime):
            raise ValueError("La fecha y hora de la cita no es válida.")
        if not agenda.contiene(fecha_hora):
            raise ValueError(
                "La fecha y hora no corresponde a una franja de la agenda."
            )
        if fecha_hora <= datetime.now():
            raise ValueError("La cita debe programarse para una fecha futura.")

        self.__id_cita = id_cita
        self.__paciente = paciente
        self.__medico = medico
        self.__agenda = agenda
        self.__fecha_hora = fecha_hora
        self.__motivo = self.__validar_motivo(motivo)
        self.__estado = EstadoCita.PENDIENTE
        self.__reprogramaciones = 0
        self.__creada_en = datetime.now()
        self.__actualizada_en = self.__creada_en

    @staticmethod
    def __validar_motivo(valor: str) -> str:
        """Valida y limpia el motivo de consulta."""
        if not isinstance(valor, str):
            raise ValueError("El motivo de consulta debe ser texto.")
        motivo = " ".join(valor.strip().split())
        if len(motivo) < 5:
            raise ValueError("El motivo de consulta debe tener al menos 5 caracteres.")
        if len(motivo) > 200:
            raise ValueError("El motivo de consulta no puede superar 200 caracteres.")
        return motivo

    @property
    def id_cita(self) -> int:
        """Devuelve el identificador de la cita."""
        return self.__id_cita

    @property
    def paciente(self) -> Paciente:
        """Devuelve el paciente de la cita."""
        return self.__paciente

    @property
    def medico(self) -> Medico:
        """Devuelve el médico de la cita."""
        return self.__medico

    @property
    def agenda(self) -> Agenda:
        """Devuelve la agenda asociada."""
        return self.__agenda

    @property
    def fecha_hora(self) -> datetime:
        """Devuelve la fecha y hora de la cita."""
        return self.__fecha_hora

    @property
    def motivo(self) -> str:
        """Devuelve el motivo de consulta."""
        return self.__motivo

    @property
    def estado(self) -> EstadoCita:
        """Devuelve el estado actual de la cita."""
        return self.__estado

    @property
    def reprogramaciones(self) -> int:
        """Devuelve cuántas veces se ha reprogramado la cita."""
        return self.__reprogramaciones

    @property
    def creada_en(self) -> datetime:
        """Devuelve la fecha de creación de la cita."""
        return self.__creada_en

    @property
    def actualizada_en(self) -> datetime:
        """Devuelve la última fecha de actualización."""
        return self.__actualizada_en

    @property
    def duracion_minutos(self) -> int:
        """Devuelve la duración de la cita según la agenda."""
        return self.__agenda.duracion_minutos

    @property
    def hora_fin(self) -> datetime:
        """Devuelve la fecha y hora de finalización."""
        return self.__fecha_hora + timedelta(minutes=self.duracion_minutos)

    @property
    def esta_activa(self) -> bool:
        """Indica si la cita puede modificarse o cancelarse."""
        return self.__estado in ESTADOS_ACTIVOS

    @property
    def valor_consulta(self) -> float:
        """Calcula el valor de la consulta aplicando la tarifa del médico."""
        return self.__medico.calcular_tarifa(self.__medico.tarifa_base)

    @property
    def copago(self) -> float:
        """Calcula el copago del paciente sobre el valor de la consulta."""
        return self.__paciente.calcular_tarifa(self.valor_consulta)

    @property
    def valor_neto(self) -> float:
        """Devuelve el valor que asume la EPS o el sistema de salud."""
        return round(self.valor_consulta - self.copago, 2)

    def cancelar(self) -> None:
        """Cancela la cita si se encuentra activa.

        Raises:
            ValueError: Si la cita ya fue cancelada o atendida.
        """
        if not self.esta_activa:
            raise ValueError(
                f"No se puede cancelar una cita en estado '{self.estado.value}'."
            )
        self.__estado = EstadoCita.CANCELADA
        self.__actualizada_en = datetime.now()

    def reprogramar(self, nueva_fecha_hora: datetime, nueva_agenda: Agenda) -> None:
        """Cambia la fecha y hora de una cita activa.

        Args:
            nueva_fecha_hora: Nueva fecha y hora de la cita.
            nueva_agenda: Agenda que contiene la nueva franja.

        Raises:
            ValueError: Si la cita no está activa o la nueva franja no es válida.
        """
        if not self.esta_activa:
            raise ValueError(
                f"No se puede reprogramar una cita en estado '{self.estado.value}'."
            )
        if not isinstance(nueva_agenda, Agenda):
            raise ValueError("La nueva agenda no es válida.")
        if nueva_agenda.medico.id_persona != self.__medico.id_persona:
            raise ValueError("La nueva agenda no pertenece al médico de la cita.")
        if not isinstance(nueva_fecha_hora, datetime):
            raise ValueError("La nueva fecha y hora no es válida.")
        if not nueva_agenda.contiene(nueva_fecha_hora):
            raise ValueError("La nueva fecha y hora no pertenece a la agenda.")
        if nueva_fecha_hora <= datetime.now():
            raise ValueError("La nueva cita debe programarse para una fecha futura.")

        self.__agenda = nueva_agenda
        self.__fecha_hora = nueva_fecha_hora
        self.__estado = EstadoCita.PENDIENTE
        self.__reprogramaciones += 1
        self.__actualizada_en = datetime.now()

    def marcar_atendida(self) -> None:
        """Marca la cita como atendida.

        Raises:
            ValueError: Si la cita no está activa.
        """
        if not self.esta_activa:
            raise ValueError(
                f"No se puede atender una cita en estado '{self.estado.value}'."
            )
        self.__estado = EstadoCita.ATENDIDA
        self.__actualizada_en = datetime.now()

    def marcar_no_asistio(self) -> None:
        """Marca la cita como inasistencia.

        Raises:
            ValueError: Si la cita no está activa.
        """
        if not self.esta_activa:
            raise ValueError(
                f"No se puede marcar inasistencia en estado '{self.estado.value}'."
            )
        self.__estado = EstadoCita.NO_ASISTIO
        self.__actualizada_en = datetime.now()

    def resumen(self) -> str:
        """Genera el comprobante legible de la cita."""
        lineas = [
            "=" * 66,
            "COMPROBANTE DE CITA MÉDICA".center(66),
            "=" * 66,
            f"{'Cita N.º':<18}: {self.id_cita}",
            f"{'Estado':<18}: {self.estado.value.capitalize()}",
            f"{'Paciente':<18}: {self.paciente.nombre} ({self.paciente.documento})",
            f"{'EPS':<18}: {self.paciente.eps}",
            f"{'Médico':<18}: {self.medico.nombre}",
            f"{'Especialidad':<18}: {self.medico.especialidad}",
            f"{'Consultorio':<18}: {self.agenda.consultorio.nombre} - "
            f"{self.agenda.consultorio.ubicacion}",
            f"{'Fecha y hora':<18}: {self.fecha_hora:%d/%m/%Y %H:%M}",
            f"{'Duración':<18}: {self.duracion_minutos} minutos",
            f"{'Motivo':<18}: {self.motivo}",
            "-" * 66,
            f"{'Valor consulta':<18}: {_formatear_moneda(self.valor_consulta)}",
            f"{'Copago paciente':<18}: {_formatear_moneda(self.copago)}",
            f"{'Valor EPS':<18}: {_formatear_moneda(self.valor_neto)}",
            f"{'Reprogramaciones':<18}: {self.reprogramaciones}",
            "=" * 66,
        ]
        return "\n".join(lineas)

    def mostrar_informacion(self) -> str:
        """Devuelve el comprobante de la cita."""
        return self.resumen()

    def __str__(self) -> str:
        """Devuelve una representación compacta de la cita."""
        return (
            f"Cita #{self.id_cita} | {self.fecha_hora:%d/%m/%Y %H:%M} | "
            f"{self.paciente.nombre} con {self.medico.nombre} | "
            f"{self.estado.value}"
        )

    def __repr__(self) -> str:
        """Representación técnica útil para depuración."""
        return (
            f"CitaMedica(id_cita={self.id_cita}, "
            f"fecha_hora={self.fecha_hora!r}, estado={self.estado.value!r})"
        )
