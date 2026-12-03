"""Modelo de paciente con su información demográfica y de afiliación."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from models.persona import Persona


class TipoAfiliacion(Enum):
    """Tipos de afiliación manejados por el prototipo."""

    SUBSIDIADO = "Subsidiado"
    CONTRIBUTIVO = "Contributivo"
    PARTICULAR = "Particular"

    @property
    def porcentaje_copago(self) -> float:
        """Devuelve el porcentaje que paga el paciente sobre la consulta."""
        porcentajes = {
            TipoAfiliacion.SUBSIDIADO: 0.10,
            TipoAfiliacion.CONTRIBUTIVO: 0.20,
            TipoAfiliacion.PARTICULAR: 1.00,
        }
        return porcentajes[self]


class Paciente(Persona):
    """Paciente registrado en la clínica.

    Hereda los datos comunes de ``Persona`` y agrega la fecha de nacimiento,
    la EPS y el tipo de afiliación. Su implementación de ``calcular_tarifa``
    representa el copago que debe asumir el paciente.
    """

    def __init__(
        self,
        id_persona: int,
        nombre: str,
        documento: str,
        telefono: str,
        correo: str,
        fecha_nacimiento: date,
        eps: str,
        tipo_afiliacion: TipoAfiliacion = TipoAfiliacion.CONTRIBUTIVO,
    ) -> None:
        """Crea un paciente con datos validados.

        Args:
            id_persona: Identificador único.
            nombre: Nombre completo.
            documento: Documento de identidad.
            telefono: Teléfono de contacto.
            correo: Correo electrónico.
            fecha_nacimiento: Fecha de nacimiento.
            eps: Entidad promotora de salud.
            tipo_afiliacion: Régimen de afiliación del paciente.

        Raises:
            ValueError: Si la fecha, la EPS o la afiliación no son válidas.
        """
        super().__init__(id_persona, nombre, documento, telefono, correo)
        self.__fecha_nacimiento = self.__validar_fecha_nacimiento(fecha_nacimiento)
        self.eps = eps
        self.tipo_afiliacion = tipo_afiliacion

    @staticmethod
    def __validar_fecha_nacimiento(valor: date) -> date:
        """Valida que la fecha de nacimiento sea real y no futura."""
        if isinstance(valor, datetime) or not isinstance(valor, date):
            raise ValueError("La fecha de nacimiento debe ser una fecha válida.")
        hoy = date.today()
        if valor > hoy:
            raise ValueError("La fecha de nacimiento no puede ser futura.")
        edad = hoy.year - valor.year - ((hoy.month, hoy.day) < (valor.month, valor.day))
        if edad > 120:
            raise ValueError("La edad del paciente no puede superar los 120 años.")
        return valor

    @property
    def fecha_nacimiento(self) -> date:
        """Devuelve la fecha de nacimiento."""
        return self.__fecha_nacimiento

    @property
    def edad(self) -> int:
        """Calcula la edad actual del paciente en años cumplidos."""
        hoy = date.today()
        return (
            hoy.year
            - self.__fecha_nacimiento.year
            - (
                (hoy.month, hoy.day)
                < (self.__fecha_nacimiento.month, self.__fecha_nacimiento.day)
            )
        )

    @property
    def eps(self) -> str:
        """Devuelve la EPS del paciente."""
        return self.__eps

    @eps.setter
    def eps(self, valor: str) -> None:
        """Asigna una EPS validada."""
        self.__eps = self._validar_texto(valor, "EPS", 2, 100)

    @property
    def tipo_afiliacion(self) -> TipoAfiliacion:
        """Devuelve el tipo de afiliación."""
        return self.__tipo_afiliacion

    @tipo_afiliacion.setter
    def tipo_afiliacion(self, valor: TipoAfiliacion) -> None:
        """Asigna un tipo de afiliación válido."""
        if not isinstance(valor, TipoAfiliacion):
            raise ValueError("El tipo de afiliación no es válido.")
        self.__tipo_afiliacion = valor

    def calcular_tarifa(self, valor_base: float) -> float:
        """Calcula el copago del paciente según su tipo de afiliación.

        Args:
            valor_base: Valor de la consulta.

        Returns:
            El copago que debe pagar el paciente.
        """
        monto = self._validar_monto(valor_base, "valor base")
        return round(monto * self.tipo_afiliacion.porcentaje_copago, 2)

    def rol(self) -> str:
        """Devuelve el rol del objeto."""
        return "Paciente"

    def mostrar_informacion(self) -> str:
        """Devuelve una descripción legible del paciente."""
        return (
            f"Paciente #{self.id_persona}: {self.nombre} | "
            f"Documento: {self.documento} | Edad: {self.edad} años | "
            f"EPS: {self.eps} | Afiliación: {self.tipo_afiliacion.value}"
        )
