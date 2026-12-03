"""Menú interactivo del Sistema de Gestión de Citas Médicas.

El programa funciona en memoria y utiliza datos de prueba para demostrar los
cuatro pilares de la programación orientada a objetos: abstracción,
encapsulamiento, herencia y polimorfismo.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Callable

from models import CitaMedica, TipoAfiliacion
from services import Clinica, SistemaCitasError


ANCHO_SEPARADOR = 78


def _recortar(texto: str, ancho: int) -> str:
    """Recorta un texto para que no rompa el formato de las tablas."""
    if len(texto) <= ancho:
        return texto
    return texto[: ancho - 3] + "..."


def _separador(caracter: str = "-", ancho: int = ANCHO_SEPARADOR) -> str:
    """Genera una línea separadora para la consola."""
    return caracter * ancho


def leer_texto(mensaje: str, minimo: int = 1) -> str:
    """Solicita un texto obligatorio hasta que cumpla la longitud mínima."""
    while True:
        valor = input(mensaje).strip()
        if len(valor) >= minimo:
            return valor
        print(f"Debe ingresar al menos {minimo} caracteres.")


def leer_entero(
    mensaje: str,
    minimo: int,
    maximo: int,
    defecto: int | None = None,
) -> int:
    """Solicita un entero dentro de un rango, con valor por defecto opcional."""
    while True:
        valor = input(mensaje).strip()
        if not valor and defecto is not None:
            return defecto
        if not valor:
            print("Debe ingresar un número.")
            continue
        try:
            numero = int(valor)
        except ValueError:
            print("Ingrese un número entero válido.")
            continue
        if minimo <= numero <= maximo:
            return numero
        print(f"El valor debe estar entre {minimo} y {maximo}.")


def leer_monto(mensaje: str) -> float:
    """Solicita un monto numérico mayor que cero."""
    while True:
        valor = input(mensaje).strip().replace("$", "").replace(" ", "")
        try:
            numero = float(valor)
        except ValueError:
            print("Ingrese un monto numérico válido, sin separadores.")
            continue
        if numero > 0:
            return numero
        print("El monto debe ser mayor que cero.")


def leer_fecha(mensaje: str) -> date:
    """Solicita una fecha en formato dd/mm/aaaa."""
    while True:
        valor = input(mensaje).strip()
        try:
            return datetime.strptime(valor, "%d/%m/%Y").date()
        except ValueError:
            print("Formato inválido. Use dd/mm/aaaa, por ejemplo 25/12/2026.")


def leer_hora(mensaje: str) -> time:
    """Solicita una hora en formato de 24 horas o de 12 horas."""
    while True:
        valor = input(mensaje).strip().upper()
        for formato in ("%H:%M", "%I:%M %p"):
            try:
                return datetime.strptime(valor, formato).time()
            except ValueError:
                continue
        print("Formato inválido. Use HH:MM, por ejemplo 08:30.")


def leer_tipo_afiliacion() -> TipoAfiliacion:
    """Solicita el tipo de afiliación del paciente."""
    print("Tipo de afiliación:")
    print("  1. Subsidiado")
    print("  2. Contributivo")
    print("  3. Particular")
    opcion = leer_entero("Seleccione una opción: ", 1, 3)
    return {
        1: TipoAfiliacion.SUBSIDIADO,
        2: TipoAfiliacion.CONTRIBUTIVO,
        3: TipoAfiliacion.PARTICULAR,
    }[opcion]


def pausar() -> None:
    """Espera a que el usuario presione Enter para continuar."""
    input("\nPresione Enter para continuar...")


def cargar_datos_prueba(clinica: Clinica) -> None:
    """Carga pacientes, médicos, consultorios, agendas y citas de ejemplo."""
    consultorio_uno = clinica.registrar_consultorio(
        "Consultorio 101",
        "Piso 1 - Ala Norte",
    )
    consultorio_dos = clinica.registrar_consultorio(
        "Consultorio 202",
        "Piso 2 - Ala Sur",
    )
    consultorio_tres = clinica.registrar_consultorio(
        "Consultorio 303",
        "Piso 3 - Especialidades",
    )

    paciente_uno = clinica.registrar_paciente(
        "Ana María Gómez Ruiz",
        "1023456789",
        "3001234567",
        "ana.gomez@example.com",
        date(1994, 8, 17),
        "Nueva EPS",
        TipoAfiliacion.CONTRIBUTIVO,
    )
    paciente_dos = clinica.registrar_paciente(
        "Carlos Pérez",
        "1034567890",
        "3012345678",
        "carlos.perez@example.com",
        date(1978, 2, 25),
        "Sanitas",
        TipoAfiliacion.SUBSIDIADO,
    )
    paciente_tres = clinica.registrar_paciente(
        "Lucía Ramírez",
        "1045678901",
        "3023456789",
        "lucia.ramirez@example.com",
        date(2012, 11, 3),
        "Famisanar",
        TipoAfiliacion.SUBSIDIADO,
    )

    medico_uno = clinica.registrar_medico(
        "Laura Albarracín",
        "900123456",
        "3101234567",
        "laura.albarracin@example.com",
        "Medicina General",
        "RM-12345",
        80000.0,
    )
    medico_dos = clinica.registrar_medico(
        "Yeison Ipia",
        "901234567",
        "3112345678",
        "yeison.ipia@example.com",
        "Cardiología",
        "RM-54321",
        150000.0,
    )
    medico_tres = clinica.registrar_medico(
        "Ana Mosquera",
        "902345678",
        "3123456789",
        "ana.mosquera@example.com",
        "Pediatría",
        "RM-98765",
        120000.0,
    )

    manana = date.today() + timedelta(days=1)
    pasado_manana = date.today() + timedelta(days=2)

    clinica.registrar_agenda(
        medico_uno.id_persona,
        consultorio_uno.id_consultorio,
        manana,
        time(8, 0),
        time(11, 0),
        30,
    )
    clinica.registrar_agenda(
        medico_dos.id_persona,
        consultorio_dos.id_consultorio,
        manana,
        time(9, 0),
        time(12, 0),
        30,
    )
    clinica.registrar_agenda(
        medico_tres.id_persona,
        consultorio_tres.id_consultorio,
        manana,
        time(14, 0),
        time(17, 0),
        30,
    )
    clinica.registrar_agenda(
        medico_uno.id_persona,
        consultorio_uno.id_consultorio,
        pasado_manana,
        time(8, 0),
        time(11, 0),
        30,
    )

    clinica.agendar_cita(
        paciente_uno.id_persona,
        medico_uno.id_persona,
        datetime.combine(manana, time(8, 0)),
        "Control de presión arterial",
    )
    clinica.agendar_cita(
        paciente_dos.id_persona,
        medico_dos.id_persona,
        datetime.combine(manana, time(9, 0)),
        "Dolor en el pecho al hacer ejercicio",
    )
    clinica.agendar_cita(
        paciente_tres.id_persona,
        medico_tres.id_persona,
        datetime.combine(manana, time(14, 0)),
        "Control pediátrico de crecimiento",
    )


def mostrar_bienvenida(clinica: Clinica) -> None:
    """Muestra el encabezado y un resumen de los datos precargados."""
    print(_separador("="))
    print("SISTEMA DE GESTIÓN DE CITAS MÉDICAS - PROTOTIPO POO".center(ANCHO_SEPARADOR))
    print(_separador("="))
    print("Datos de prueba cargados automáticamente:")
    print(
        "  Pacientes: "
        + ", ".join(
            f"{paciente.id_persona}={paciente.nombre}"
            for paciente in clinica.listar_pacientes()
        )
    )
    print(
        "  Médicos: "
        + ", ".join(
            f"{medico.id_persona}={medico.nombre} ({medico.especialidad})"
            for medico in clinica.listar_medicos()
        )
    )
    print(
        "  Consultorios: "
        + ", ".join(
            f"{consultorio.id_consultorio}={consultorio.nombre}"
            for consultorio in clinica.listar_consultorios()
        )
    )
    print("Sugerencia: use la opción 11 para ver el catálogo completo.")


def mostrar_menu() -> None:
    """Imprime el menú principal."""
    print("\n" + _separador())
    print("MENÚ PRINCIPAL".center(ANCHO_SEPARADOR))
    print(_separador())
    print("  1. Registrar paciente")
    print("  2. Registrar médico")
    print("  3. Registrar consultorio")
    print("  4. Registrar agenda médica")
    print("  5. Consultar disponibilidad")
    print("  6. Agendar cita")
    print("  7. Consultar citas")
    print("  8. Reprogramar cita")
    print("  9. Cancelar cita")
    print(" 10. Ver resumen de cita")
    print(" 11. Ver catálogo general")
    print("  0. Salir")
    print(_separador())


def imprimir_pacientes(clinica: Clinica) -> None:
    """Muestra la tabla de pacientes registrados."""
    pacientes = clinica.listar_pacientes()
    print("\nPACIENTES REGISTRADOS")
    print(_separador())
    if not pacientes:
        print("No hay pacientes registrados.")
        return
    print(
        f"{'ID':>4}  {'Nombre':<26}  {'Documento':<14}  "
        f"{'EPS':<18}  {'Afiliación':<12}  {'Edad':>4}"
    )
    print(_separador())
    for paciente in pacientes:
        print(
            f"{paciente.id_persona:>4}  "
            f"{_recortar(paciente.nombre, 26):<26}  "
            f"{paciente.documento:<14}  "
            f"{_recortar(paciente.eps, 18):<18}  "
            f"{paciente.tipo_afiliacion.value:<12}  "
            f"{paciente.edad:>4}"
        )


def imprimir_medicos(clinica: Clinica) -> None:
    """Muestra la tabla de médicos registrados."""
    medicos = clinica.listar_medicos()
    print("\nMÉDICOS REGISTRADOS")
    print(_separador())
    if not medicos:
        print("No hay médicos registrados.")
        return
    print(
        f"{'ID':>4}  {'Nombre':<26}  {'Especialidad':<20}  "
        f"{'Registro':<14}  {'Tarifa':>12}"
    )
    print(_separador())
    for medico in medicos:
        print(
            f"{medico.id_persona:>4}  "
            f"{_recortar(medico.nombre, 26):<26}  "
            f"{_recortar(medico.especialidad, 20):<20}  "
            f"{medico.registro_profesional:<14}  "
            f"$ {medico.tarifa_base:>10,.0f}"
        )


def imprimir_consultorios(clinica: Clinica) -> None:
    """Muestra la tabla de consultorios registrados."""
    consultorios = clinica.listar_consultorios()
    print("\nCONSULTORIOS REGISTRADOS")
    print(_separador())
    if not consultorios:
        print("No hay consultorios registrados.")
        return
    print(f"{'ID':>4}  {'Nombre':<24}  {'Ubicación':<42}")
    print(_separador())
    for consultorio in consultorios:
        print(
            f"{consultorio.id_consultorio:>4}  "
            f"{_recortar(consultorio.nombre, 24):<24}  "
            f"{_recortar(consultorio.ubicacion, 42):<42}"
        )


def imprimir_agendas(clinica: Clinica, medico_id: int | None = None) -> None:
    """Muestra las agendas registradas, opcionalmente filtradas por médico."""
    agendas = clinica.listar_agendas(medico_id=medico_id)
    print("\nAGENDAS REGISTRADAS")
    print(_separador())
    if not agendas:
        print("No hay agendas registradas para el filtro indicado.")
        return
    print(
        f"{'ID':>4}  {'Médico':<24}  {'Consultorio':<20}  "
        f"{'Fecha':<12}  {'Horario':<13}  {'Duración':>8}"
    )
    print(_separador())
    for agenda in agendas:
        print(
            f"{agenda.id_agenda:>4}  "
            f"{_recortar(agenda.medico.nombre, 24):<24}  "
            f"{_recortar(agenda.consultorio.nombre, 20):<20}  "
            f"{agenda.fecha:%d/%m/%Y}  "
            f"{agenda.hora_inicio:%H:%M}-{agenda.hora_fin:%H:%M}  "
            f"{agenda.duracion_minutos:>6} min"
        )


def imprimir_citas(citas: list[CitaMedica]) -> None:
    """Muestra una tabla compacta de citas."""
    print("\nCITAS")
    print(_separador())
    if not citas:
        print("No hay citas para el filtro indicado.")
        return
    print(
        f"{'ID':>4}  {'Fecha y hora':<16}  {'Paciente':<22}  "
        f"{'Médico':<22}  {'Estado':<12}"
    )
    print(_separador())
    for cita in citas:
        print(
            f"{cita.id_cita:>4}  "
            f"{cita.fecha_hora:%d/%m/%Y %H:%M}  "
            f"{_recortar(cita.paciente.nombre, 22):<22}  "
            f"{_recortar(cita.medico.nombre, 22):<22}  "
            f"{cita.estado.value:<12}"
        )


def accion_registrar_paciente(clinica: Clinica) -> None:
    """Registra un paciente desde el menú."""
    print("\n--- REGISTRO DE PACIENTE ---")
    nombre = leer_texto("Nombre completo: ", 3)
    documento = leer_texto("Documento de identidad: ", 5)
    telefono = leer_texto("Teléfono: ", 7)
    correo = leer_texto("Correo electrónico: ", 5)
    fecha_nacimiento = leer_fecha("Fecha de nacimiento (dd/mm/aaaa): ")
    eps = leer_texto("EPS: ", 2)
    tipo_afiliacion = leer_tipo_afiliacion()

    paciente = clinica.registrar_paciente(
        nombre,
        documento,
        telefono,
        correo,
        fecha_nacimiento,
        eps,
        tipo_afiliacion,
    )
    print(f"\nPaciente registrado con ID {paciente.id_persona}.")
    print(paciente.mostrar_informacion())


def accion_registrar_medico(clinica: Clinica) -> None:
    """Registra un médico desde el menú."""
    print("\n--- REGISTRO DE MÉDICO ---")
    nombre = leer_texto("Nombre completo: ", 3)
    documento = leer_texto("Documento de identidad: ", 5)
    telefono = leer_texto("Teléfono: ", 7)
    correo = leer_texto("Correo electrónico: ", 5)
    especialidad = leer_texto("Especialidad: ", 3)
    registro = leer_texto("Registro profesional: ", 4)
    tarifa = leer_monto("Tarifa base de la consulta: ")

    medico = clinica.registrar_medico(
        nombre,
        documento,
        telefono,
        correo,
        especialidad,
        registro,
        tarifa,
    )
    print(f"\nMédico registrado con ID {medico.id_persona}.")
    print(medico.mostrar_informacion())


def accion_registrar_consultorio(clinica: Clinica) -> None:
    """Registra un consultorio desde el menú."""
    print("\n--- REGISTRO DE CONSULTORIO ---")
    nombre = leer_texto("Nombre del consultorio: ", 2)
    ubicacion = leer_texto("Ubicación: ", 3)
    consultorio = clinica.registrar_consultorio(nombre, ubicacion)
    print(f"\nConsultorio registrado con ID {consultorio.id_consultorio}.")
    print(consultorio.mostrar_informacion())


def accion_registrar_agenda(clinica: Clinica) -> None:
    """Registra una agenda médica desde el menú."""
    print("\n--- REGISTRO DE AGENDA ---")
    imprimir_medicos(clinica)
    medico_id = leer_entero("ID del médico: ", 1, 999999)
    imprimir_consultorios(clinica)
    consultorio_id = leer_entero("ID del consultorio: ", 1, 999999)
    fecha = leer_fecha("Fecha de la agenda (dd/mm/aaaa): ")
    hora_inicio = leer_hora("Hora de inicio (HH:MM): ")
    hora_fin = leer_hora("Hora de finalización (HH:MM): ")
    duracion = leer_entero(
        "Duración de cada cita en minutos [30]: ",
        5,
        240,
        defecto=30,
    )

    agenda = clinica.registrar_agenda(
        medico_id,
        consultorio_id,
        fecha,
        hora_inicio,
        hora_fin,
        duracion,
    )
    print(f"\nAgenda registrada con ID {agenda.id_agenda}.")
    print(agenda.mostrar_informacion())


def accion_consultar_disponibilidad(clinica: Clinica) -> None:
    """Consulta y muestra las franjas disponibles de un médico."""
    print("\n--- CONSULTA DE DISPONIBILIDAD ---")
    imprimir_medicos(clinica)
    medico_id = leer_entero("ID del médico: ", 1, 999999)
    fecha = leer_fecha("Fecha a consultar (dd/mm/aaaa): ")

    medico = clinica.buscar_medico(medico_id)
    agendas = clinica.listar_agendas(medico_id=medico_id, fecha=fecha)
    disponibles = clinica.obtener_disponibilidad(medico_id, fecha)

    print(f"\nDisponibilidad de {medico.nombre} para {fecha:%d/%m/%Y}")
    print(_separador())
    if not agendas:
        print("El médico no tiene agendas registradas para esa fecha.")
        return
    for agenda in agendas:
        print(
            f"Agenda #{agenda.id_agenda} | {agenda.consultorio.nombre} | "
            f"{agenda.hora_inicio:%H:%M}-{agenda.hora_fin:%H:%M} | "
            f"franjas de {agenda.duracion_minutos} min"
        )
    if not disponibles:
        print("No hay franjas libres para esa fecha.")
        return
    print("\nFranjas disponibles:")
    for indice, franja in enumerate(disponibles, start=1):
        print(f"  {indice:>2}. {franja:%H:%M}")


def accion_agendar_cita(clinica: Clinica) -> None:
    """Agenda una cita seleccionando una franja disponible."""
    print("\n--- AGENDAR CITA ---")
    imprimir_pacientes(clinica)
    paciente_id = leer_entero("ID del paciente: ", 1, 999999)
    imprimir_medicos(clinica)
    medico_id = leer_entero("ID del médico: ", 1, 999999)
    fecha = leer_fecha("Fecha de la cita (dd/mm/aaaa): ")

    disponibles = clinica.obtener_disponibilidad(medico_id, fecha)
    if not disponibles:
        print("\nNo hay franjas disponibles para esa fecha.")
        return

    print("\nFranjas disponibles:")
    for indice, franja in enumerate(disponibles, start=1):
        print(f"  {indice:>2}. {franja:%H:%M}")
    seleccion = leer_entero(
        "Seleccione el número de la franja: ",
        1,
        len(disponibles),
    )
    motivo = leer_texto("Motivo de consulta: ", 5)

    cita = clinica.agendar_cita(
        paciente_id,
        medico_id,
        disponibles[seleccion - 1],
        motivo,
    )
    print("\nCita agendada correctamente.")
    print(cita.resumen())


def accion_consultar_citas(clinica: Clinica) -> None:
    """Consulta citas por paciente, médico, fecha o de forma general."""
    print("\n--- CONSULTAR CITAS ---")
    print("  1. Por paciente")
    print("  2. Por médico")
    print("  3. Por fecha")
    print("  4. Todas")
    print("  0. Volver")
    opcion = leer_entero("Seleccione una opción: ", 0, 4)
    if opcion == 0:
        return

    if opcion == 1:
        imprimir_pacientes(clinica)
        paciente_id = leer_entero("ID del paciente: ", 1, 999999)
        citas = clinica.listar_citas_por_paciente(paciente_id)
    elif opcion == 2:
        imprimir_medicos(clinica)
        medico_id = leer_entero("ID del médico: ", 1, 999999)
        citas = clinica.listar_citas_por_medico(medico_id)
    elif opcion == 3:
        fecha = leer_fecha("Fecha a consultar (dd/mm/aaaa): ")
        citas = clinica.listar_citas_por_fecha(fecha)
    else:
        citas = clinica.listar_citas()

    imprimir_citas(citas)


def accion_reprogramar_cita(clinica: Clinica) -> None:
    """Reprograma una cita activa a otra franja del mismo médico."""
    print("\n--- REPROGRAMAR CITA ---")
    citas_activas = [cita for cita in clinica.listar_citas() if cita.esta_activa]
    imprimir_citas(citas_activas)
    if not citas_activas:
        return

    cita_id = leer_entero("ID de la cita a reprogramar: ", 1, 999999)
    cita = clinica.buscar_cita(cita_id)
    if not cita.esta_activa:
        print("La cita seleccionada no está activa.")
        return

    nueva_fecha = leer_fecha("Nueva fecha (dd/mm/aaaa): ")
    disponibles = clinica.obtener_disponibilidad(
        cita.medico.id_persona,
        nueva_fecha,
    )
    if not disponibles:
        print("\nNo hay franjas disponibles para esa fecha.")
        return

    print("\nFranjas disponibles:")
    for indice, franja in enumerate(disponibles, start=1):
        print(f"  {indice:>2}. {franja:%H:%M}")
    seleccion = leer_entero(
        "Seleccione el número de la nueva franja: ",
        1,
        len(disponibles),
    )
    cita = clinica.reprogramar_cita(cita_id, disponibles[seleccion - 1])
    print("\nCita reprogramada correctamente.")
    print(cita.resumen())


def accion_cancelar_cita(clinica: Clinica) -> None:
    """Cancela una cita activa."""
    print("\n--- CANCELAR CITA ---")
    citas_activas = [cita for cita in clinica.listar_citas() if cita.esta_activa]
    imprimir_citas(citas_activas)
    if not citas_activas:
        return

    cita_id = leer_entero("ID de la cita a cancelar: ", 1, 999999)
    cita = clinica.cancelar_cita(cita_id)
    print(f"\nLa cita #{cita.id_cita} fue cancelada.")
    print(cita.resumen())


def accion_ver_resumen(clinica: Clinica) -> None:
    """Muestra el comprobante de una cita."""
    print("\n--- RESUMEN DE CITA ---")
    imprimir_citas(clinica.listar_citas())
    cita_id = leer_entero("ID de la cita: ", 1, 999999)
    print()
    print(clinica.resumen_cita(cita_id))


def accion_ver_catalogo(clinica: Clinica) -> None:
    """Muestra el catálogo completo de datos del sistema."""
    imprimir_pacientes(clinica)
    imprimir_medicos(clinica)
    imprimir_consultorios(clinica)
    imprimir_agendas(clinica)
    imprimir_citas(clinica.listar_citas())


def main() -> None:
    """Punto de entrada del menú interactivo."""
    clinica = Clinica()
    cargar_datos_prueba(clinica)
    mostrar_bienvenida(clinica)

    acciones: dict[int, Callable[[Clinica], None]] = {
        1: accion_registrar_paciente,
        2: accion_registrar_medico,
        3: accion_registrar_consultorio,
        4: accion_registrar_agenda,
        5: accion_consultar_disponibilidad,
        6: accion_agendar_cita,
        7: accion_consultar_citas,
        8: accion_reprogramar_cita,
        9: accion_cancelar_cita,
        10: accion_ver_resumen,
        11: accion_ver_catalogo,
    }

    while True:
        mostrar_menu()
        try:
            opcion = leer_entero("Seleccione una opción: ", 0, 11)
            if opcion == 0:
                print("\nGracias por usar el sistema de citas médicas.")
                break
            accion = acciones.get(opcion)
            if accion is None:
                print("Opción no disponible.")
                continue
            accion(clinica)
            pausar()
        except SistemaCitasError as exc:
            print(f"\n[ERROR DE NEGOCIO] {exc}")
            pausar()
        except ValueError as exc:
            print(f"\n[ERROR DE VALIDACIÓN] {exc}")
            pausar()
        except KeyboardInterrupt:
            print("\n\nSaliendo del sistema...")
            break
        except EOFError:
            print("\n\nEntrada finalizada. Saliendo...")
            break


if __name__ == "__main__":
    main()
