"""Servicio central para la gestión de pacientes, agendas y citas."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from models import Agenda, CitaMedica, Consultorio, Medico, Paciente, TipoAfiliacion
from services.excepciones import (
    ConflictoHorarioError,
    DatosInvalidosError,
    EstadoCitaInvalidoError,
    HorarioNoDisponibleError,
    RecursoNoEncontradoError,
)


class Clinica:
    """Orquesta el registro y la programación de citas médicas.

    Mantiene las colecciones en memoria, asigna identificadores y aplica las
    reglas de negocio: disponibilidad, cruces de horario, estados de cita y
    existencia de recursos.
    """

    def __init__(self) -> None:
        """Inicializa las colecciones y los contadores del sistema."""
        self.__pacientes: dict[int, Paciente] = {}
        self.__medicos: dict[int, Medico] = {}
        self.__consultorios: dict[int, Consultorio] = {}
        self.__agendas: dict[int, Agenda] = {}
        self.__citas: dict[int, CitaMedica] = {}
        self.__siguiente_id: dict[str, int] = {
            "paciente": 0,
            "medico": 0,
            "consultorio": 0,
            "agenda": 0,
            "cita": 0,
        }

    def __nuevo_id(self, tipo: str) -> int:
        """Genera el siguiente identificador para una colección."""
        self.__siguiente_id[tipo] += 1
        return self.__siguiente_id[tipo]

    def __validar_documento_unico(self, documento: str) -> None:
        """Comprueba que el documento no esté registrado como paciente o médico."""
        if not isinstance(documento, str) or not documento.strip():
            raise DatosInvalidosError("El documento no puede estar vacío.")
        normalizado = documento.strip().upper()
        personas = list(self.__pacientes.values()) + list(self.__medicos.values())
        if any(persona.documento == normalizado for persona in personas):
            raise DatosInvalidosError(
                f"Ya existe una persona registrada con el documento {normalizado}."
            )

    def registrar_paciente(
        self,
        nombre: str,
        documento: str,
        telefono: str,
        correo: str,
        fecha_nacimiento: date,
        eps: str,
        tipo_afiliacion: TipoAfiliacion = TipoAfiliacion.CONTRIBUTIVO,
    ) -> Paciente:
        """Registra un paciente en el sistema.

        Args:
            nombre: Nombre completo.
            documento: Documento de identidad único.
            telefono: Teléfono de contacto.
            correo: Correo electrónico.
            fecha_nacimiento: Fecha de nacimiento.
            eps: EPS del paciente.
            tipo_afiliacion: Régimen de afiliación.

        Returns:
            El paciente registrado con su identificador.

        Raises:
            DatosInvalidosError: Si algún dato no es válido o el documento existe.
        """
        self.__validar_documento_unico(documento)
        id_paciente = self.__nuevo_id("paciente")
        try:
            paciente = Paciente(
                id_persona=id_paciente,
                nombre=nombre,
                documento=documento,
                telefono=telefono,
                correo=correo,
                fecha_nacimiento=fecha_nacimiento,
                eps=eps,
                tipo_afiliacion=tipo_afiliacion,
            )
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc

        self.__pacientes[paciente.id_persona] = paciente
        return paciente

    def registrar_medico(
        self,
        nombre: str,
        documento: str,
        telefono: str,
        correo: str,
        especialidad: str,
        registro_profesional: str,
        tarifa_base: float,
    ) -> Medico:
        """Registra un médico en el sistema.

        Args:
            nombre: Nombre completo.
            documento: Documento de identidad único.
            telefono: Teléfono de contacto.
            correo: Correo electrónico.
            especialidad: Especialidad médica.
            registro_profesional: Registro o tarjeta profesional.
            tarifa_base: Valor base de la consulta.

        Returns:
            El médico registrado con su identificador.

        Raises:
            DatosInvalidosError: Si algún dato no es válido o el documento existe.
        """
        self.__validar_documento_unico(documento)
        id_medico = self.__nuevo_id("medico")
        try:
            medico = Medico(
                id_persona=id_medico,
                nombre=nombre,
                documento=documento,
                telefono=telefono,
                correo=correo,
                especialidad=especialidad,
                registro_profesional=registro_profesional,
                tarifa_base=tarifa_base,
            )
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc

        self.__medicos[medico.id_persona] = medico
        return medico

    def registrar_consultorio(self, nombre: str, ubicacion: str) -> Consultorio:
        """Registra un consultorio físico.

        Args:
            nombre: Nombre o número del consultorio.
            ubicacion: Piso, ala o referencia de ubicación.

        Returns:
            El consultorio registrado.

        Raises:
            DatosInvalidosError: Si los datos no son válidos.
        """
        id_consultorio = self.__nuevo_id("consultorio")
        try:
            consultorio = Consultorio(id_consultorio, nombre, ubicacion)
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc

        self.__consultorios[consultorio.id_consultorio] = consultorio
        return consultorio

    def registrar_agenda(
        self,
        medico_id: int,
        consultorio_id: int,
        fecha: date,
        hora_inicio: time,
        hora_fin: time,
        duracion_minutos: int = 30,
    ) -> Agenda:
        """Registra una agenda de atención para un médico.

        Args:
            medico_id: Identificador del médico.
            consultorio_id: Identificador del consultorio.
            fecha: Fecha de la jornada.
            hora_inicio: Hora de inicio.
            hora_fin: Hora de finalización.
            duracion_minutos: Duración de cada cita.

        Returns:
            La agenda registrada.

        Raises:
            RecursoNoEncontradoError: Si el médico o el consultorio no existen.
            DatosInvalidosError: Si la agenda no tiene franjas futuras o sus datos
                son inválidos.
            ConflictoHorarioError: Si el médico o el consultorio ya tienen una
                agenda que se cruza.
        """
        medico = self.buscar_medico(medico_id)
        consultorio = self.buscar_consultorio(consultorio_id)

        if not isinstance(fecha, date):
            raise DatosInvalidosError("La fecha de la agenda no es válida.")
        if not isinstance(hora_inicio, time) or not isinstance(hora_fin, time):
            raise DatosInvalidosError("Las horas de la agenda no son válidas.")
        if hora_fin <= hora_inicio:
            raise DatosInvalidosError(
                "La hora final debe ser mayor que la hora inicial."
            )
        if (
            isinstance(duracion_minutos, bool)
            or not isinstance(duracion_minutos, int)
            or duracion_minutos <= 0
        ):
            raise DatosInvalidosError("La duración debe ser un entero positivo.")

        inicio = datetime.combine(fecha, hora_inicio)
        fin = datetime.combine(fecha, hora_fin)
        if fin <= datetime.now():
            raise DatosInvalidosError(
                "La agenda debe tener al menos una franja futura."
            )

        for agenda in self.__agendas.values():
            if agenda.fecha != fecha:
                continue
            if not self.__hay_cruce_horarios(
                inicio,
                fin,
                agenda.fecha_hora_inicio,
                agenda.fecha_hora_fin,
            ):
                continue
            if agenda.medico.id_persona == medico_id:
                raise ConflictoHorarioError(
                    "El médico ya tiene una agenda que se cruza con ese horario."
                )
            if agenda.consultorio.id_consultorio == consultorio_id:
                raise ConflictoHorarioError(
                    "El consultorio ya está ocupado en ese horario."
                )

        id_agenda = self.__nuevo_id("agenda")
        try:
            agenda = Agenda(
                id_agenda=id_agenda,
                medico=medico,
                consultorio=consultorio,
                fecha=fecha,
                hora_inicio=hora_inicio,
                hora_fin=hora_fin,
                duracion_minutos=duracion_minutos,
            )
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc

        self.__agendas[agenda.id_agenda] = agenda
        return agenda

    def buscar_paciente(self, paciente_id: int) -> Paciente:
        """Busca un paciente por identificador.

        Raises:
            RecursoNoEncontradoError: Si el paciente no existe.
        """
        try:
            return self.__pacientes[paciente_id]
        except KeyError as exc:
            raise RecursoNoEncontradoError(
                f"No existe un paciente con ID {paciente_id}."
            ) from exc

    def buscar_medico(self, medico_id: int) -> Medico:
        """Busca un médico por identificador.

        Raises:
            RecursoNoEncontradoError: Si el médico no existe.
        """
        try:
            return self.__medicos[medico_id]
        except KeyError as exc:
            raise RecursoNoEncontradoError(
                f"No existe un médico con ID {medico_id}."
            ) from exc

    def buscar_consultorio(self, consultorio_id: int) -> Consultorio:
        """Busca un consultorio por identificador.

        Raises:
            RecursoNoEncontradoError: Si el consultorio no existe.
        """
        try:
            return self.__consultorios[consultorio_id]
        except KeyError as exc:
            raise RecursoNoEncontradoError(
                f"No existe un consultorio con ID {consultorio_id}."
            ) from exc

    def buscar_cita(self, cita_id: int) -> CitaMedica:
        """Busca una cita por identificador.

        Raises:
            RecursoNoEncontradoError: Si la cita no existe.
        """
        try:
            return self.__citas[cita_id]
        except KeyError as exc:
            raise RecursoNoEncontradoError(
                f"No existe una cita con ID {cita_id}."
            ) from exc

    def agendar_cita(
        self,
        paciente_id: int,
        medico_id: int,
        fecha_hora: datetime,
        motivo: str,
    ) -> CitaMedica:
        """Agenda una cita validando disponibilidad y cruces de horario.

        Args:
            paciente_id: Identificador del paciente.
            medico_id: Identificador del médico.
            fecha_hora: Fecha y hora exacta de una franja de agenda.
            motivo: Motivo de consulta.

        Returns:
            La cita creada.

        Raises:
            RecursoNoEncontradoError: Si el paciente o el médico no existen.
            DatosInvalidosError: Si la fecha no es futura o el motivo es inválido.
            HorarioNoDisponibleError: Si no hay agenda para esa franja.
            ConflictoHorarioError: Si el paciente o el médico ya tienen una cita.
        """
        paciente = self.buscar_paciente(paciente_id)
        medico = self.buscar_medico(medico_id)
        self.__validar_fecha_futura(fecha_hora)
        agenda = self.__buscar_agenda_disponible(medico_id, fecha_hora)
        fin = fecha_hora + timedelta(minutes=agenda.duracion_minutos)

        if self.__hay_cruce(
            fecha_hora,
            fin,
            paciente_id=paciente.id_persona,
        ):
            raise ConflictoHorarioError(
                "El paciente ya tiene una cita que se cruza con ese horario."
            )
        if self.__hay_cruce(
            fecha_hora,
            fin,
            medico_id=medico.id_persona,
        ):
            raise ConflictoHorarioError(
                "El médico ya tiene una cita que se cruza con ese horario."
            )

        id_cita = self.__nuevo_id("cita")
        try:
            cita = CitaMedica(
                id_cita=id_cita,
                paciente=paciente,
                medico=medico,
                agenda=agenda,
                fecha_hora=fecha_hora,
                motivo=motivo,
            )
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc

        self.__citas[cita.id_cita] = cita
        return cita

    def reprogramar_cita(self, cita_id: int, nueva_fecha_hora: datetime) -> CitaMedica:
        """Reprograma una cita activa dentro de la agenda del mismo médico.

        Args:
            cita_id: Identificador de la cita.
            nueva_fecha_hora: Nueva fecha y hora de una franja disponible.

        Returns:
            La cita actualizada.

        Raises:
            RecursoNoEncontradoError: Si la cita no existe.
            EstadoCitaInvalidoError: Si la cita no está activa.
            DatosInvalidosError: Si la nueva fecha no es válida o es la misma.
            HorarioNoDisponibleError: Si no hay agenda para la nueva franja.
            ConflictoHorarioError: Si la nueva franja se cruza con otra cita.
        """
        cita = self.buscar_cita(cita_id)
        if not cita.esta_activa:
            raise EstadoCitaInvalidoError(
                f"No se puede reprogramar una cita en estado "
                f"'{cita.estado.value}'."
            )
        if nueva_fecha_hora == cita.fecha_hora:
            raise DatosInvalidosError(
                "La nueva fecha y hora debe ser diferente a la actual."
            )

        self.__validar_fecha_futura(nueva_fecha_hora)
        agenda = self.__buscar_agenda_disponible(
            cita.medico.id_persona,
            nueva_fecha_hora,
        )
        fin = nueva_fecha_hora + timedelta(minutes=agenda.duracion_minutos)

        if self.__hay_cruce(
            nueva_fecha_hora,
            fin,
            paciente_id=cita.paciente.id_persona,
            excluir_cita_id=cita.id_cita,
        ):
            raise ConflictoHorarioError(
                "El paciente ya tiene otra cita que se cruza con ese horario."
            )
        if self.__hay_cruce(
            nueva_fecha_hora,
            fin,
            medico_id=cita.medico.id_persona,
            excluir_cita_id=cita.id_cita,
        ):
            raise ConflictoHorarioError(
                "El médico ya tiene otra cita que se cruza con ese horario."
            )

        try:
            cita.reprogramar(nueva_fecha_hora, agenda)
        except ValueError as exc:
            raise DatosInvalidosError(str(exc)) from exc
        return cita

    def cancelar_cita(self, cita_id: int) -> CitaMedica:
        """Cancela una cita activa y libera su franja.

        Args:
            cita_id: Identificador de la cita.

        Returns:
            La cita cancelada.

        Raises:
            RecursoNoEncontradoError: Si la cita no existe.
            EstadoCitaInvalidoError: Si la cita no está activa.
        """
        cita = self.buscar_cita(cita_id)
        if not cita.esta_activa:
            raise EstadoCitaInvalidoError(
                f"No se puede cancelar una cita en estado '{cita.estado.value}'."
            )
        try:
            cita.cancelar()
        except ValueError as exc:
            raise EstadoCitaInvalidoError(str(exc)) from exc
        return cita

    def obtener_disponibilidad(self, medico_id: int, fecha: date) -> list[datetime]:
        """Obtiene las franjas libres de un médico para una fecha.

        Args:
            medico_id: Identificador del médico.
            fecha: Fecha a consultar.

        Returns:
            Lista ordenada de fechas y horas disponibles.

        Raises:
            RecursoNoEncontradoError: Si el médico no existe.
            DatosInvalidosError: Si la fecha no es válida o es pasada.
        """
        self.buscar_medico(medico_id)
        if not isinstance(fecha, date):
            raise DatosInvalidosError("La fecha de consulta no es válida.")
        if fecha < date.today():
            raise DatosInvalidosError(
                "No se puede consultar disponibilidad de fechas pasadas."
            )

        ahora = datetime.now()
        disponibles: list[datetime] = []
        for agenda in self.__agendas.values():
            if agenda.medico.id_persona != medico_id or agenda.fecha != fecha:
                continue
            for franja in agenda.franjas():
                if franja <= ahora:
                    continue
                fin = franja + timedelta(minutes=agenda.duracion_minutos)
                if self.__hay_cruce(franja, fin, medico_id=medico_id):
                    continue
                disponibles.append(franja)

        return sorted(disponibles)

    def listar_pacientes(self) -> list[Paciente]:
        """Devuelve los pacientes ordenados por nombre."""
        return sorted(self.__pacientes.values(), key=lambda paciente: paciente.nombre)

    def listar_medicos(self) -> list[Medico]:
        """Devuelve los médicos ordenados por nombre."""
        return sorted(self.__medicos.values(), key=lambda medico: medico.nombre)

    def listar_consultorios(self) -> list[Consultorio]:
        """Devuelve los consultorios ordenados por nombre."""
        return sorted(
            self.__consultorios.values(),
            key=lambda consultorio: consultorio.nombre,
        )

    def listar_agendas(
        self,
        medico_id: int | None = None,
        fecha: date | None = None,
    ) -> list[Agenda]:
        """Lista agendas filtrando opcionalmente por médico y fecha.

        Args:
            medico_id: Identificador del médico, si se desea filtrar.
            fecha: Fecha de la agenda, si se desea filtrar.

        Returns:
            Lista ordenada de agendas.

        Raises:
            RecursoNoEncontradoError: Si el médico indicado no existe.
            DatosInvalidosError: Si la fecha indicada no es válida.
        """
        if medico_id is not None:
            self.buscar_medico(medico_id)
        if fecha is not None and not isinstance(fecha, date):
            raise DatosInvalidosError("La fecha de consulta no es válida.")

        agendas = [
            agenda
            for agenda in self.__agendas.values()
            if (medico_id is None or agenda.medico.id_persona == medico_id)
            and (fecha is None or agenda.fecha == fecha)
        ]
        return sorted(
            agendas,
            key=lambda agenda: (
                agenda.fecha,
                agenda.hora_inicio,
                agenda.medico.nombre,
            ),
        )

    def listar_citas_por_paciente(self, paciente_id: int) -> list[CitaMedica]:
        """Lista las citas de un paciente ordenadas por fecha.

        Raises:
            RecursoNoEncontradoError: Si el paciente no existe.
        """
        self.buscar_paciente(paciente_id)
        return sorted(
            (
                cita
                for cita in self.__citas.values()
                if cita.paciente.id_persona == paciente_id
            ),
            key=lambda cita: cita.fecha_hora,
        )

    def listar_citas_por_medico(self, medico_id: int) -> list[CitaMedica]:
        """Lista las citas de un médico ordenadas por fecha.

        Raises:
            RecursoNoEncontradoError: Si el médico no existe.
        """
        self.buscar_medico(medico_id)
        return sorted(
            (
                cita
                for cita in self.__citas.values()
                if cita.medico.id_persona == medico_id
            ),
            key=lambda cita: cita.fecha_hora,
        )

    def listar_citas_por_fecha(self, fecha: date) -> list[CitaMedica]:
        """Lista las citas de una fecha ordenadas por hora.

        Raises:
            DatosInvalidosError: Si la fecha no es válida.
        """
        if not isinstance(fecha, date):
            raise DatosInvalidosError("La fecha de consulta no es válida.")
        return sorted(
            (
                cita
                for cita in self.__citas.values()
                if cita.fecha_hora.date() == fecha
            ),
            key=lambda cita: cita.fecha_hora,
        )

    def listar_citas(self) -> list[CitaMedica]:
        """Lista todas las citas ordenadas por fecha."""
        return sorted(self.__citas.values(), key=lambda cita: cita.fecha_hora)

    def resumen_cita(self, cita_id: int) -> str:
        """Devuelve el comprobante de una cita.

        Raises:
            RecursoNoEncontradoError: Si la cita no existe.
        """
        return self.buscar_cita(cita_id).resumen()

    @staticmethod
    def __hay_cruce_horarios(
        inicio_uno: datetime,
        fin_uno: datetime,
        inicio_dos: datetime,
        fin_dos: datetime,
    ) -> bool:
        """Indica si dos intervalos de tiempo se cruzan."""
        return inicio_uno < fin_dos and inicio_dos < fin_uno

    @staticmethod
    def __validar_fecha_futura(fecha_hora: datetime) -> None:
        """Valida que una fecha y hora sean futuras."""
        if not isinstance(fecha_hora, datetime):
            raise DatosInvalidosError("La fecha y hora de la cita no es válida.")
        if fecha_hora <= datetime.now():
            raise DatosInvalidosError(
                "La cita debe programarse para una fecha y hora futuras."
            )

    def __buscar_agenda_disponible(
        self,
        medico_id: int,
        fecha_hora: datetime,
    ) -> Agenda:
        """Busca la agenda que contiene exactamente una franja."""
        for agenda in self.__agendas.values():
            if (
                agenda.medico.id_persona == medico_id
                and agenda.fecha == fecha_hora.date()
                and agenda.contiene(fecha_hora)
            ):
                return agenda
        raise HorarioNoDisponibleError(
            "No hay disponibilidad para la fecha y hora seleccionadas. "
            "Consulte las franjas disponibles del médico."
        )

    def __hay_cruce(
        self,
        inicio: datetime,
        fin: datetime,
        *,
        paciente_id: int | None = None,
        medico_id: int | None = None,
        excluir_cita_id: int | None = None,
    ) -> bool:
        """Comprueba si una franja se cruza con citas activas."""
        for cita in self.__citas.values():
            if not cita.esta_activa or cita.id_cita == excluir_cita_id:
                continue
            if paciente_id is not None and cita.paciente.id_persona != paciente_id:
                continue
            if medico_id is not None and cita.medico.id_persona != medico_id:
                continue
            if self.__hay_cruce_horarios(inicio, fin, cita.fecha_hora, cita.hora_fin):
                return True
        return False
