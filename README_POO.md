# Sistema de Gestión de Citas Médicas - Prototipo POO

Prototipo académico en Python 3 para administrar pacientes, médicos, consultorios, agendas y citas médicas. El sistema funciona en consola, en memoria y sin dependencias externas obligatorias.

Este módulo toma como referencia el dominio de **SabanaByte** (`apiClinica/`, `HU1-HU5` y `README.md`), pero no importa FastAPI, SQLAlchemy ni Pydantic. Por eso puede ejecutarse con Python estándar y no modifica el backend ni el cliente web existentes.

## Requisitos

- Python 3.10 o superior.
- No requiere instalación de paquetes externos.
- No requiere base de datos.

## Ejecución

Desde la raíz del repositorio:

```bash
python3 main.py
```

Al iniciar, el sistema carga datos de prueba y muestra el menú principal.

## Pruebas

```bash
python3 -m unittest discover -s tests -v
```

También se puede verificar la sintaxis con:

```bash
python3 -m compileall models services main.py tests
```

## Estructura

```text
SabanaByte/
├── main.py
├── README_POO.md
├── models/
│   ├── __init__.py
│   ├── persona.py
│   ├── paciente.py
│   ├── medico.py
│   ├── consultorio.py
│   ├── agenda.py
│   └── cita.py
├── services/
│   ├── __init__.py
│   ├── excepciones.py
│   └── clinica.py
└── tests/
    ├── __init__.py
    └── test_clinica.py
```

### Responsabilidad de cada archivo

- `main.py`: menú interactivo, lectura de datos, datos de prueba y presentación de resultados.
- `models/persona.py`: clase abstracta `Persona` y validaciones comunes.
- `models/paciente.py`: paciente, edad, EPS, tipo de afiliación y cálculo de copago.
- `models/medico.py`: médico, especialidad, registro profesional, tarifa y recargo.
- `models/consultorio.py`: consultorio y ubicación.
- `models/agenda.py`: disponibilidad, franjas horarias y validación de rangos.
- `models/cita.py`: cita médica, estados, cancelación, reprogramación y comprobante.
- `services/excepciones.py`: errores de negocio controlados.
- `services/clinica.py`: servicio central con registros, disponibilidad, cruces, listados y citas.
- `tests/test_clinica.py`: pruebas unitarias con `unittest`.

## Datos de prueba

El sistema precarga automáticamente:

- Pacientes con IDs `1`, `2` y `3`.
- Médicos con IDs `1`, `2` y `3`.
- Consultorios con IDs `1`, `2` y `3`.
- Agendas para el día siguiente y el día posterior.
- Tres citas iniciales para demostrar los listados.

Las fechas se calculan con `date.today()`, de modo que los datos siempre quedan en el futuro.

## Funcionalidades

1. Registrar pacientes y médicos con sus datos de contacto, especialidad y tarifa.
2. Registrar consultorios y agendas médicas.
3. Consultar franjas disponibles por médico y fecha.
4. Agendar citas validando disponibilidad y cruces de horario.
5. Listar citas por paciente, médico, fecha o de forma general.
6. Reprogramar citas activas a otra franja del mismo médico.
7. Cancelar citas y liberar automáticamente la franja.
8. Mostrar un comprobante con paciente, médico, consultorio, fecha, motivo y valores.

## Reglas de negocio principales

- Una cita debe estar en una franja exacta de la agenda del médico.
- La fecha y hora de la cita deben ser futuras.
- Un médico no puede tener dos citas activas que se crucen.
- Un paciente no puede tener dos citas activas que se crucen.
- Un médico o consultorio no puede tener agendas solapadas.
- No se permite duplicar documentos de pacientes o médicos.
- Solo se cancelan o reprograman citas activas (`pendiente` o `confirmada`).
- Una cita cancelada deja de ocupar su franja.
- Los identificadores inexistentes generan un error controlado.
- Las fechas, horas, textos y montos se validan antes de registrarse.

## Aplicación de los cuatro pilares de la POO

### Abstracción

`Persona` es una clase abstracta construida con `abc.ABC`. Define el contrato común de pacientes y médicos mediante los métodos abstractos:

- `mostrar_informacion()`.
- `calcular_tarifa(valor_base)`.
- `rol()`.

Ningún objeto `Persona` puede instanciarse directamente; cada rol concreto debe implementar el contrato.

### Encapsulamiento

Los modelos usan atributos privados con doble guion bajo, por ejemplo `__nombre`, `__documento`, `__tarifa_base` o `__estado`. El acceso se realiza mediante propiedades `@property` y setters que validan los datos antes de asignarlos.

También se encapsulan las colecciones internas de `Clinica`: pacientes, médicos, consultorios, agendas y citas solo se modifican mediante métodos públicos del servicio.

### Herencia

`Paciente` y `Medico` heredan de `Persona`. Ambos reutilizan los datos y validaciones comunes y agregan sus propios atributos y comportamientos:

- `Paciente`: fecha de nacimiento, EPS, afiliación y copago.
- `Medico`: especialidad, registro profesional, tarifa y recargo.

### Polimorfismo

`Paciente` y `Medico` sobrescriben los métodos abstractos:

- `mostrar_informacion()` presenta información diferente según el rol.
- `calcular_tarifa()` calcula el copago del paciente o el honorario del médico.
- `rol()` devuelve el nombre del rol correspondiente.

Además, `CitaMedica` utiliza esos métodos sin conocer la clase concreta, lo que permite extender el sistema con nuevos roles sin modificar la lógica central.

## Manejo de excepciones

El sistema define una jerarquía propia en `services/excepciones.py`:

- `SistemaCitasError`.
- `DatosInvalidosError`.
- `RecursoNoEncontradoError`.
- `HorarioNoDisponibleError`.
- `ConflictoHorarioError`.
- `EstadoCitaInvalidoError`.

`main.py` captura estos errores y los presenta al usuario sin cerrar el programa. También controla `ValueError`, `KeyboardInterrupt` y `EOFError`.

## Resumen técnico para el informe

El Sistema de Gestión de Citas Médicas se desarrolló en Python 3 con una arquitectura modular compuesta por modelos de dominio, servicios de aplicación y una interfaz de consola. La abstracción se materializó en la clase `Persona`, definida con `abc.ABC`, que establece los métodos comunes de presentación, cálculo tarifario y rol. El encapsulamiento se aplicó mediante atributos privados, propiedades y validaciones en los setters, evitando estados inválidos. La herencia permitió especializar `Paciente` y `Medico` a partir de `Persona`, mientras que el polimorfismo se evidenció en la sobrescritura de `mostrar_informacion()` y `calcular_tarifa()`. La lógica de agendamiento se concentró en el servicio `Clinica`, que valida existencia de recursos, fechas futuras, franjas de agenda, cruces de horario y estados de cita. El sistema utiliza excepciones propias y pruebas unitarias con `unittest`, lo que facilita el mantenimiento, la explicación técnica y la demostración funcional del prototipo.

Referencia sugerida en APA 7:

```text
Elaboración propia. (2026). Sistema de Gestión de Citas Médicas [Código fuente].
Corporación Universitaria Iberoamericana.
```

## Alcance y limitaciones

Este prototipo implementa el alcance solicitado para la actividad: registro, agenda, citas, reprogramación, cancelación, listados y resumen. No incluye autenticación, roles, base de datos, interfaz web, cola FIFO ni regla de 48 horas. La información se conserva únicamente en memoria mientras el programa está en ejecución.
