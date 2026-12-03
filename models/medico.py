"""Modelo de médico especialista con su tarifa profesional."""

from __future__ import annotations

import re
import unicodedata

from models.persona import Persona


RECARGOS_ESPECIALIDAD = {
    "medicina general": 0.00,
    "cardiologia": 0.35,
    "pediatria": 0.20,
    "ginecologia": 0.25,
    "dermatologia": 0.15,
    "ortopedia": 0.30,
    "neurologia": 0.40,
}


def _normalizar_texto(valor: str) -> str:
    """Quita tildes y normaliza un texto para comparaciones."""
    sin_tildes = "".join(
        caracter
        for caracter in unicodedata.normalize("NFD", valor)
        if unicodedata.category(caracter) != "Mn"
    )
    return " ".join(sin_tildes.lower().split())


class Medico(Persona):
    """Profesional de la salud que atiende citas.

    Hereda de ``Persona`` y agrega especialidad, registro profesional y tarifa
    base. Su implementación de ``calcular_tarifa`` aplica un recargo según la
    especialidad, lo que ejemplifica el polimorfismo del sistema.
    """

    def __init__(
        self,
        id_persona: int,
        nombre: str,
        documento: str,
        telefono: str,
        correo: str,
        especialidad: str,
        registro_profesional: str,
        tarifa_base: float,
    ) -> None:
        """Crea un médico con sus datos profesionales validados.

        Args:
            id_persona: Identificador único.
            nombre: Nombre completo.
            documento: Documento de identidad.
            telefono: Teléfono de contacto.
            correo: Correo electrónico.
            especialidad: Especialidad médica.
            registro_profesional: Tarjeta o registro profesional.
            tarifa_base: Valor base de la consulta.

        Raises:
            ValueError: Si algún dato profesional no es válido.
        """
        super().__init__(id_persona, nombre, documento, telefono, correo)
        self.especialidad = especialidad
        self.__registro_profesional = self.__validar_registro(registro_profesional)
        self.tarifa_base = tarifa_base

    @staticmethod
    def __validar_registro(valor: str) -> str:
        """Valida y normaliza el registro profesional."""
        if not isinstance(valor, str):
            raise ValueError("El registro profesional debe ser texto.")
        registro = valor.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{4,30}", registro):
            raise ValueError(
                "El registro profesional debe tener entre 4 y 30 caracteres "
                "alfanuméricos o guiones."
            )
        return registro

    @property
    def especialidad(self) -> str:
        """Devuelve la especialidad médica."""
        return self.__especialidad

    @especialidad.setter
    def especialidad(self, valor: str) -> None:
        """Asigna una especialidad validada."""
        self.__especialidad = self._validar_texto(valor, "especialidad", 3, 80)

    @property
    def registro_profesional(self) -> str:
        """Devuelve el registro profesional."""
        return self.__registro_profesional

    @property
    def tarifa_base(self) -> float:
        """Devuelve la tarifa base de la consulta."""
        return self.__tarifa_base

    @tarifa_base.setter
    def tarifa_base(self, valor: float) -> None:
        """Asigna una tarifa base positiva."""
        monto = self._validar_monto(valor, "tarifa base")
        if monto <= 0:
            raise ValueError("La tarifa base debe ser mayor que cero.")
        self.__tarifa_base = round(monto, 2)

    @property
    def recargo_especialidad(self) -> float:
        """Devuelve el recargo asociado a la especialidad."""
        clave = _normalizar_texto(self.especialidad)
        return RECARGOS_ESPECIALIDAD.get(clave, 0.0)

    def calcular_tarifa(self, valor_base: float) -> float:
        """Calcula el honorario médico aplicando el recargo de la especialidad.

        Args:
            valor_base: Tarifa base de la consulta.

        Returns:
            El valor final de la consulta.
        """
        monto = self._validar_monto(valor_base, "valor base")
        return round(monto * (1 + self.recargo_especialidad), 2)

    def rol(self) -> str:
        """Devuelve el rol del objeto."""
        return "Médico"

    def mostrar_informacion(self) -> str:
        """Devuelve una descripción legible del médico."""
        recargo = self.recargo_especialidad * 100
        return (
            f"Médico #{self.id_persona}: {self.nombre} | "
            f"Especialidad: {self.especialidad} | "
            f"Registro: {self.registro_profesional} | "
            f"Tarifa base: $ {self.tarifa_base:,.0f} | "
            f"Recargo: {recargo:.0f}%"
        )
