"""Modelo del consultorio donde se atienden las citas."""

from __future__ import annotations


class Consultorio:
    """Representa un espacio físico de atención médica.

    Attributes:
        id_consultorio: Identificador único asignado por el servicio.
        nombre: Nombre o número del consultorio.
        ubicacion: Ubicación dentro de la institución.
    """

    def __init__(self, id_consultorio: int, nombre: str, ubicacion: str) -> None:
        """Crea un consultorio con datos validados.

        Args:
            id_consultorio: Identificador entero positivo.
            nombre: Nombre o número del consultorio.
            ubicacion: Piso, ala o referencia de ubicación.

        Raises:
            ValueError: Si el identificador o los textos no son válidos.
        """
        if (
            isinstance(id_consultorio, bool)
            or not isinstance(id_consultorio, int)
            or id_consultorio <= 0
        ):
            raise ValueError("El identificador del consultorio debe ser positivo.")
        self.__id_consultorio = id_consultorio
        self.nombre = nombre
        self.ubicacion = ubicacion

    @staticmethod
    def __validar_texto(
        valor: str,
        campo: str,
        minimo: int = 2,
        maximo: int = 120,
    ) -> str:
        """Valida y limpia un texto obligatorio."""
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

    @property
    def id_consultorio(self) -> int:
        """Devuelve el identificador del consultorio."""
        return self.__id_consultorio

    @property
    def nombre(self) -> str:
        """Devuelve el nombre del consultorio."""
        return self.__nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        """Asigna un nombre validado."""
        self.__nombre = self.__validar_texto(valor, "nombre", 2, 80)

    @property
    def ubicacion(self) -> str:
        """Devuelve la ubicación del consultorio."""
        return self.__ubicacion

    @ubicacion.setter
    def ubicacion(self, valor: str) -> None:
        """Asigna una ubicación validada."""
        self.__ubicacion = self.__validar_texto(valor, "ubicación", 3, 120)

    def mostrar_informacion(self) -> str:
        """Devuelve una descripción legible del consultorio."""
        return (
            f"Consultorio #{self.id_consultorio}: {self.nombre} | "
            f"Ubicación: {self.ubicacion}"
        )

    def __str__(self) -> str:
        """Representa el consultorio mediante su descripción."""
        return self.mostrar_informacion()
