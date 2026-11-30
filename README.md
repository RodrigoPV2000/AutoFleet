1. FlotaCore — Sistema de gestión de flotas de transporte
FlotaCore es una aplicación de escritorio para administrar una flota de vehículos de carga y pasajeros. Combina un motor de negocio en C++17 (modelado orientado a objetos, validaciones y persistencia) con una interfaz gráfica en Python/Tkinter que consume el motor a través de ctypes, sin duplicar lógica en la capa visual.
Propósito. Centralizar el registro de vehículos, conductores, viajes y mantenimientos de una empresa de transporte, garantizando reglas de negocio consistentes (por ejemplo, que un vehículo en mantenimiento o en viaje no pueda asignarse a otro viaje).
Campo de aplicación. Logística y transporte: empresas con flotas de camiones, autobuses y vehículos utilitarios que necesitan controlar disponibilidad, kilometraje, costos de mantenimiento y consumo estimado de combustible.
Funcionalidades principales
Registro de vehículos de tres tipos: `Camión`, `Autobús` y `Utilitario` (jerarquía con polimorfismo).
Registro de conductores con licencia única.
Asignación y cierre de viajes, con control automático de disponibilidad de vehículo y conductor.
Mantenimiento: historial por vehículo, cambio manual a estado «en mantenimiento» y alerta de servicio cada 10 000 km.
Reportes: costo total de mantenimiento, reporte por vehículo y consumo estimado por viaje.
Persistencia en archivos de texto versionados (`data/*.dat`) con escritura segura (archivo temporal + respaldo `.bak`) y bitácora de errores de carga.
Reglas de negocio implementadas en el motor
Tipo	Tarifa por km	Consumo estimado por km	Costo de mantenimiento
Camión	2.50	0.32	km × tarifa + servicios + 100 por eje
Autobús	3.20	0.28	km × tarifa + servicios
Utilitario	1.40	0.11	km × tarifa + servicios
Un vehículo requiere servicio cuando ha recorrido 10 000 km o más desde su último mantenimiento registrado.
---
2. Arquitectura del sistema y diagrama UML
El sistema se organiza en tres capas: GUI Python → puente ctypes → motor C++ expuesto mediante una API C (`extern "C"`). Toda la lógica de negocio reside en C++; Python solo presenta datos y envía órdenes.
2.1 Diagrama de clases del motor C++ (`namespace fc`)
```mermaid
classDiagram
    direction TB

    class ErrorFlota {
        <<exception>>
        +int codigo
    }

    class IPersistible {
        <<interface>>
        +serializar() string
        +deserializar(linea) void
    }

    class RegistroMantenimiento {
        <<struct>>
        +int idVehiculo
        +string fecha
        +string descripcion
        +double costo
        +double kmAlMomento
        +serializar() string
        +desdeLinea(linea) RegistroMantenimiento
    }

    class EstadoVehiculo {
        <<enumeration>>
        DISPONIBLE
        EN_VIAJE
        EN_MANTENIMIENTO
    }

    class EstadoViaje {
        <<enumeration>>
        ACTIVO
        FINALIZADO
    }

    class Vehiculo {
        <<abstract>>
        #int id_
        #string placa_
        #string marca_
        #string modelo_
        #double kilometraje_
        #EstadoVehiculo estado_
        +acumularKm(km) void
        +registrarMantenimiento(registro) void
        +requiereServicio() bool
        +tipo() string
        +tarifaKm() double
        +consumoEstimado(km) double
        +costoMantenimiento() double
    }

    class Camion {
        <<final>>
        -double capacidadKg_
        -int numEjes_
        +costoMantenimiento() double
    }

    class Autobus {
        <<final>>
        -int asientos_
        -bool tieneClima_
    }

    class Utilitario {
        <<final>>
        -double volumenM3_
    }

    class Conductor {
        +int id
        +string nombre
        +string licencia
        +bool disponible
    }

    class Viaje {
        +int id
        +int idVehiculo
        +int idConductor
        +string origen
        +string destino
        +double km
        +EstadoViaje estado
    }

    class Flota {
        -int proximoVehiculo_
        -int proximoConductor_
        -int proximoViaje_
        +registrarVehiculo(tipo, placa, marca, modelo, extra1, extra2) int
        +registrarConductor(nombre, licencia) int
        +asignarViaje(idVehiculo, idConductor, origen, destino) int
        +finalizarViaje(idViaje, km) void
        +registrarMantenimiento(idVehiculo, fecha, descripcion, costo) void
        +cambiarEstadoVehiculo(idVehiculo, mantenimiento) void
        +reporteVehiculo(id) string
        +consumoViaje(id) double
        +costoTotalMantenimiento() double
    }

    class RepositorioArchivo {
        -string directorio_
        +cargar(flota) int
        +guardar(flota) void
    }

    class MotorFlota {
        +iniciar(directorio) int
        +guardar() void
        +flota() Flota
    }

    IPersistible <|.. Vehiculo
    IPersistible <|.. Conductor
    IPersistible <|.. Viaje
    Vehiculo <|-- Camion
    Vehiculo <|-- Autobus
    Vehiculo <|-- Utilitario

    Vehiculo "1" *-- "0..*" RegistroMantenimiento : historial_
    Vehiculo ..> EstadoVehiculo
    Viaje ..> EstadoViaje

    Flota "1" *-- "0..*" Vehiculo : vehiculos_ unique_ptr
    Flota "1" *-- "0..*" Conductor : conductores_
    Flota "1" *-- "0..*" Viaje : viajes_
    Viaje ..> Vehiculo : idVehiculo
    Viaje ..> Conductor : idConductor
    Flota ..> ErrorFlota : lanza

    MotorFlota "1" *-- "1" Flota
    MotorFlota "1" *-- "1" RepositorioArchivo
    RepositorioArchivo ..> Flota : friend, carga y guarda
```
2.2 Flujo de comunicación C++ ↔ ctypes ↔ GUI
```mermaid
flowchart LR
    subgraph PY["Python 3.10+"]
        GUI["frontend/app.py<br/>GUI Tkinter"]
        CT["frontend/motor_flota.py<br/>MotorFlotaPy usa ctypes.CDLL"]
    end

    subgraph LIB["Biblioteca dinámica: libflota.so / flota.dll / libflota.dylib"]
        API["bridge/flota_api.cpp<br/>API C extern C con FlotaHandle opaco"]
        subgraph CPP["Motor C++17 - namespace fc"]
            MF["MotorFlota"]
            FL["Flota<br/>Vehiculo, Camion, Autobus, Utilitario<br/>Conductor, Viaje"]
            RP["RepositorioArchivo"]
        end
    end

    DATA[("data/*.dat<br/>vehiculos, conductores<br/>mantenimientos, viajes")]

    GUI -->|"invoca métodos"| CT
    CT -->|"argtypes y restype<br/>bytes UTF-8, c_double, c_void_p"| API
    API -->|"try/catch: excepción a código int"| MF
    MF --> FL
    MF --> RP
    RP <-->|"lectura y escritura segura"| DATA
    API -.->|"código negativo + flota_ultimo_error"| CT
    CT -.->|"lanza ErrorMotor"| GUI
```
2.3 Secuencia de una llamada (asignar un viaje)
```mermaid
sequenceDiagram
    participant G as GUI (app.py)
    participant P as MotorFlotaPy (ctypes)
    participant A as API C (flota_api.cpp)
    participant M as Motor C++ (fc::Flota)

    G->>P: asignar_viaje(1, 1, "Puebla", "CDMX")
    P->>A: flota_asignar_viaje(h, 1, 1, b"Puebla", b"CDMX")
    A->>M: asignarViaje(1, 1, "Puebla", "CDMX")
    alt Operación válida
        M-->>A: id del nuevo viaje
        A-->>P: entero positivo
        P-->>G: id del viaje
    else Se lanza ErrorFlota
        M-->>A: ErrorFlota(-3, mensaje)
        A-->>P: -3 y guarda el mensaje en ultimoError
        P->>A: flota_ultimo_error(h, buffer, tamaño)
        A-->>P: texto del error
        P-->>G: lanza ErrorMotor(-3, mensaje)
    end
```
2.4 Contrato de códigos de retorno de la API C
Código	Significado
`>= 0`	Operación exitosa (en altas devuelve el ID creado; en `flota_iniciar`, `1` indica que la carga terminó con advertencias en `data/errores_carga.log`)
`-1`	Argumento o dato inválido (nulo, vacío, negativo, fuera de rango)
`-2`	Entidad no encontrada (vehículo, conductor o viaje)
`-3`	Conflicto de regla de negocio (placa o licencia duplicada, recurso no disponible, viaje ya finalizado)
`-4`	Error de entrada/salida en archivos de datos
`-5`	Buffer insuficiente (la capa Python lo agranda automáticamente y reintenta)
`-99`	Error interno inesperado
---
3. Requisitos del sistema
Componente	Requisito	Notas
Compilador C++	C++17 o superior: `g++` 9+, `clang++` 9+ o MSVC 2019+	Verificado con g++ 13.3 (Ubuntu 24.04). En Windows se recomienda MSYS2 / MinGW-w64. Los scripts de compilación incluidos solo contemplan `g++`.
Intérprete Python	Python 3.10+	Verificado con Python 3.12.
Paquetes Python	Ninguno externo. Solo biblioteca estándar: `ctypes`, `tkinter`, `pathlib`, `datetime`	La GUI usa Tkinter (módulo estándar), por lo que no se requiere instalar CustomTkinter ni Pillow. No existe `requirements.txt`.
Tkinter	Incluido en el instalador oficial de Python para Windows y macOS	En Debian/Ubuntu: `sudo apt install python3-tk`
Sistema operativo	Windows 10/11, Linux o macOS	La biblioteca se llama `flota.dll`, `libflota.so` o `libflota.dylib` según la plataforma; la capa Python la detecta automáticamente.
---
4. Instrucciones de compilación y ejecución
Todos los comandos se ejecutan desde la raíz del repositorio.
4.1 Linux y macOS
Compilar la biblioteca compartida
```bash
# Linux (genera libflota.so)
g++ -std=c++17 -Wall -Wextra -fPIC -shared -O3 -o libflota.so engine/flota.cpp engine/repositorio.cpp bridge/flota_api.cpp

# macOS (genera libflota.dylib)
g++ -std=c++17 -Wall -Wextra -fPIC -dynamiclib -O3 -o libflota.dylib engine/flota.cpp engine/repositorio.cpp bridge/flota_api.cpp
```
Ejecutar la interfaz gráfica
```bash
python3 frontend/app.py
```
Atajo equivalente (compila y ejecuta en un solo paso):
```bash
chmod +x scripts/*.sh
./scripts/ejecutar_linux.sh
```
4.2 Windows (PowerShell o CMD con `g++` en el PATH)
Compilar la biblioteca dinámica
```bat
g++ -std=c++17 -Wall -Wextra -O3 -shared -DFLOTA_EXPORTS -o flota.dll engine\flota.cpp engine\repositorio.cpp bridge\flota_api.cpp -static-libgcc -static-libstdc++
```
Ejecutar la interfaz gráfica
```bat
py -3 frontend\app.py
```
Atajo equivalente:
```bat
scripts\ejecutar_windows.bat
```
4.3 Ejecutar las pruebas
```bash
# Pruebas unitarias del motor C++ (23 pruebas)
mkdir -p build
g++ -std=c++17 -Wall -Wextra -o build/pruebas_engine tests/pruebas_engine.cpp engine/flota.cpp engine/repositorio.cpp
./build/pruebas_engine

# Pruebas de integración Python -> ctypes -> C++ y persistencia (requiere la biblioteca ya compilada)
python3 tests/pruebas_integracion.py
```
Salida esperada: `23 pruebas C++ aprobadas.` y `Pruebas de integración Python/C++ y persistencia aprobadas.`
> **Nota:** la biblioteca compilada (`*.so`, `*.dll`, `*.dylib`) está en `.gitignore` y **no se versiona**. Cada colaborador debe compilarla localmente antes de ejecutar la GUI. Si falta, la aplicación muestra: *«No se encuentra … Primero debes compilar el motor C++»*.
---
5. Estructura de directorios del repositorio
```text
FlotaCore/
├── engine/                      # Núcleo C++17: lógica de negocio
│   ├── flota.hpp                #   Declaraciones: IPersistible, Vehiculo y subclases, Conductor, Viaje, Flota, MotorFlota
│   ├── flota.cpp                #   Implementación del dominio, validaciones y reglas de negocio
│   └── repositorio.cpp          #   Persistencia: carga/guardado en archivos .dat
├── bridge/                      # Puente hacia Python: API C estable (extern "C")
│   ├── flota_api.h              #   Funciones exportadas, FlotaHandle y macro FLOTA_API
│   └── flota_api.cpp            #   Traducción de excepciones C++ a códigos de error
├── frontend/                    # Interfaz y capa ctypes (Python)
│   ├── motor_flota.py           #   Clase MotorFlotaPy: carga la biblioteca con ctypes
│   └── app.py                   #   GUI Tkinter (vehículos, conductores, viajes, reportes)
├── tests/
│   ├── pruebas_engine.cpp       #   Pruebas del motor C++
│   └── pruebas_integracion.py   #   Pruebas C++ <-> ctypes <-> Python
├── scripts/                     # Compilación y ejecución automatizadas
│   ├── compilar_linux.sh        #   Linux y macOS
│   ├── ejecutar_linux.sh
│   ├── compilar_windows.bat
│   └── ejecutar_windows.bat
├── data/                        # Archivos de datos generados en ejecución
│   └── .gitkeep                 #   (vehiculos.dat, conductores.dat, mantenimientos.dat, viajes.dat)
├── .gitignore
└── README.md
```
Equivalencia con la organización de referencia del curso
Carpeta de referencia	Carpeta en este repositorio
`src/engine/include`	`engine/flota.hpp` y `bridge/flota_api.h`
`src/engine/cpp`	`engine/*.cpp` y `bridge/flota_api.cpp`
`src/gui`	`frontend/`
`lib`	Raíz del repositorio (salida de la compilación: `libflota.so` / `flota.dll`, no versionada)
`data`	`data/`
Formato de datos. Cada archivo `.dat` inicia con el encabezado `#FLOTA|v1|<entidad>` y almacena un registro por línea con campos separados por `|`. Antes de sobrescribir, el motor escribe un archivo temporal y conserva un respaldo `.bak`. Las líneas inválidas no detienen la carga: se registran en `data/errores_carga.log`.
---
6. Matriz de registro de contribuciones
<!-- Reemplaza los datos entre corchetes con los de cada integrante. -->
El proyecto fue desarrollado por un equipo de tres integrantes.
Integrante	Usuario de GitHub	Módulos bajo su responsabilidad	Archivos principales
Zaul Antonio Ventura Sánchez	Lghtng	Motor de dominio C++: jerarquía de vehículos (`Camión`, `Autobús`, `Utilitario`), conductores, viajes y reglas de negocio; pruebas unitarias del motor	`engine/flota.hpp`, `engine/flota.cpp`, `tests/pruebas_engine.cpp`
Rodrigo Pacheco Valdez	RodrigoPV2000	Persistencia e integración: almacenamiento en archivos `.dat`, API C exportada, capa ctypes y pruebas de integración	`engine/repositorio.cpp`, `bridge/flota_api.h`, `bridge/flota_api.cpp`, `frontend/motor_flota.py`, `tests/pruebas_integracion.py`
Gibrán Gael Domínguez Herrera	Gibran-3	Interfaz y entrega: interfaz gráfica Tkinter, scripts de compilación/ejecución y documentación del repositorio	`frontend/app.py`, `scripts/`, `README.md`, `.gitignore`
---
7. Verificación de permisos de colaborador
Se confirma que la cuenta `p.daniel.vazquez@gmail.com` cuenta con el rol de Collaborator asignado en este repositorio, con permisos suficientes para consultar el código, el historial de commits y las contribuciones de cada integrante.
Cuenta	Rol asignado	Estado de la invitación	Fecha de asignación
`p.daniel.vazquez@gmail.com`	Collaborator	[Aceptada]	[31/11/2026]
Cómo verificarlo en GitHub: `Settings` → `Collaborators` (o `Collaborators and teams`) → comprobar que la cuenta aparece listada con el rol Collaborator y sin la etiqueta Pending invite.
