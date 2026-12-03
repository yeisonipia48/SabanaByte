"""Clase base abstracta para las personas que interactúan con la clínica."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod


class Persona(ABC):
    """Representa una persona del sistema de citas médicas.

    Esta clase concentra los datos comunes de pacientes y médicos. Al ser
    abstracta, no puede instanciarse directamente: obliga a que cada rol
    implemente su propia forma de mostrarse, de calcular tarifas y de
    identificarse.

    Attributes:
        id_persona: Identificador único asignado por el servicio ``Clinica``.
        nombre: Nombre completo de la persona.
        documento: Documento de identidad normalizado en mayúsculas.
        telefono: Número de contacto.
        correo: Correo electrónico normalizado en minúsculas.
    """

    def __init__(
        self,
        id_persona: int,
        nombre: str,
        documento: str,
        telefono: str,
        correo: str,
    ) -> None:
        """Inicializa los datos comunes y valida cada atributo.

        Args:
            id_persona: Identificador entero positivo.
            nombre: Nombre completo de la persona.
            documento: Documento de identidad único.
            telefono: Teléfono de contacto.
            correo: Correo electrónico de contacto.

        Raises:
            ValueError: Si alguno de los datos no cumple las validaciones.
        """
        self.__id_persona = self.__validar_id(id_persona)
        self.nombre = nombre
        self.__documento = self.__validar_documento(documento)
        self.telefono = telefono
        self.correo = correo

    @staticmethod
    def __validar_id(valor: int) -> int:
        """Valida que el identificador sea un entero positivo."""
        if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
            raise ValueError("El identificador debe ser un entero positivo.")
        return valor

    @staticmethod
    def _validar_texto(
        valor: str,
        campo: str,
        minimo: int = 1,
        maximo: int = 120,
    ) -> str:
        """Limpia y valida un texto obligatorio.

        Args:
            valor: Texto recibido.
            campo: Nombre del campo para construir mensajes claros.
            minimo: Cantidad mínima de caracteres.
            maximo: Cantidad máxima de caracteres.

        Returns:
            El texto sin espacios repetidos en los extremos.

        Raises:
            ValueError: Si el texto está vacío o fuera de rango.
        """
        if not isinstance(valor, str):
            raise ValueError(f"El campo '{campo}' debe ser texto.")
        texto = " ".join(valor.strip().split())
        if len(texto) < minimo:
            raise ValueError(
                f"El campo '{campo}' debe tener al menos {minimo} caracteres."
            )
        if len(texto) > maximo:
            raise ValueError(
                f"El campo '{campo}' no puede superar {maximo} caracteres."
            )
        return texto

    @staticmethod
    def __validar_documento(valor: str) -> str:
        """Valida y normaliza el documento de identidad."""
        if not isinstance(valor, str):
            raise ValueError("El documento debe ser texto.")
        documento = valor.strip().upper()
        if not re.fullmatch(r"[A-Z0-9-]{5,20}", documento):
            raise ValueError(
                "El documento debe tener entre 5 y 20 caracteres "
                "alfanuméricos o guiones."
            )
        return documento

    @staticmethod
    def __validar_telefono(valor: str) -> str:
        """Valida que el teléfono tenga al menos siete dígitos."""
        if not isinstance(valor, str):
            raise ValueError("El teléfono debe ser texto.")
        telefono = valor.strip()
        digitos = re.sub(r"\D", "", telefono)
        if len(digitos) < 7 or len(telefono) > 20:
            raise ValueError("El teléfono debe contener al menos 7 dígitos.")
        return telefono

    @staticmethod
    def __validar_correo(valor: str) -> str:
        """Valida el formato básico de un correo electrónico."""
        if not isinstance(valor, str):
            raise ValueError("El correo debe ser texto.")
        correo = valor.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            raise ValueError("El correo electrónico no tiene un formato válido.")
        return correo

    @staticmethod
    def _validar_monto(valor: float, campo: str = "valor") -> float:
        """Valida que un monto sea numérico y no negativo."""
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ValueError(f"El campo '{campo}' debe ser numérico.")
        if valor < 0:
            raise ValueError(f"El campo '{campo}' no puede ser negativo.")
        return float(valor)

    @property
    def id_persona(self) -> int:
        """Devuelve el identificador único de la persona."""
        return self.__id_persona

    @property
    def nombre(self) -> str:
        """Devuelve el nombre completo."""
        return self.__nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        """Asigna un nombre validado."""
        self.__nombre = self._validar_texto(valor, "nombre", 3, 100)

    @property
    def documento(self) -> str:
        """Devuelve el documento de identidad."""
        return self.__documento

    @property
    def telefono(self) -> str:
        """Devuelve el teléfono de contacto."""
        return self.__telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        """Asigna un teléfono validado."""
        self.__telefono = self.__validar_telefono(valor)

    @property
    def correo(self) -> str:
        """Devuelve el correo electrónico."""
        return self.__correo

    @correo.setter
    def correo(self, valor: str) -> None:
        """Asigna un correo validado."""
        self.__correo = self.__validar_correo(valor)

    def actualizar_contacto(self, telefono: str, correo: str) -> None:
        """Actualiza los datos de contacto aplicando las validaciones.

        Args:
            telefono: Nuevo teléfono.
            correo: Nuevo correo electrónico.
        """
        self.telefono = telefono
        self.correo = correo

    @abstractmethod
    def mostrar_informacion(self) -> str:
        """Devuelve una descripción legible de la persona."""

    @abstractmethod
    def calcular_tarifa(self, valor_base: float) -> float:
        """Aplica la política tarifaria correspondiente al rol.

        Args:
            valor_base: Monto base sobre el cual se calcula la tarifa.

        Returns:
            El valor calculado según el rol.
        """

    @abstractmethod
    def rol(self) -> str:
        """Devuelve el nombre del rol de la persona."""

    def __str__(self) -> str:
        """Representa la persona mediante su descripción legible."""
        return self.mostrar_informacion()

    def __repr__(self) -> str:
        """Representación técnica útil para depuración."""
        return (
            f"{self.__class__.__name__}(id_persona={self.id_persona}, "
            f"documento={self.documento!r})"
        )
