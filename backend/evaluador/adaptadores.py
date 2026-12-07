"""Un adaptador describe cómo compilar y ejecutar un lenguaje.

El código se copia a /src (solo lectura); la compilación escribe en /work y la
ejecución usa solo /work. En los lenguajes interpretados, "compilar" revisa la
sintaxis y deja una copia en /work.

Las imágenes con etiqueta fija se descargan con `docker pull`; las propias
(evaluador-pascal) se construyen con `backend/lenguajes/construir.ps1`.
"""

import shlex
from dataclasses import dataclass


@dataclass(frozen=True)
class Adaptador:
    nombre: str
    imagen: str
    archivo_fuente: str
    compilar: tuple
    ejecutar: tuple
    # Archivos que acompañan al código del estudiante en /src: (nombre, texto).
    archivos_extra: tuple = ()
    # Algunos compiladores escriben sus mensajes por la salida estándar.
    mensajes_en_salida: bool = False
    # Límite de procesos e hilos del contenedor.
    procesos: int = 64
    # Tiempo extra al ejecutar, por el arranque de la máquina virtual.
    margen_segundos: float = 0
    # Líneas del compilador que no ayudan al estudiante (por su comienzo).
    ignorar_lineas: tuple = ()
    # Límites al compilar.
    segundos_compilacion: int = 30
    memoria_compilacion_mb: int = 512
    # Tamaño máximo de un archivo y espacio temporal al compilar.
    archivo_compilacion_mb: int = 50
    tmp_compilacion_mb: int = 64


# Revisa la sintaxis sin ejecutar el programa y da un mensaje breve.
_REVISION_PYTHON = """import sys
try:
    compile(open('/src/main.py', encoding='utf-8').read(), 'main.py', 'exec')
except SyntaxError as e:
    print(f'main.py, línea {e.lineno}: {type(e).__name__}: {e.msg}', file=sys.stderr)
    if e.text:
        print(e.text.rstrip(), file=sys.stderr)
    sys.exit(1)
"""


def _sh(orden):
    return ("sh", "-c", orden)


_PROYECTO_CSHARP = """\
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
    <AssemblyName>programa</AssemblyName>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>disable</Nullable>
    <InvariantGlobalization>true</InvariantGlobalization>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems>
    <TreatWarningsAsErrors>false</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <Compile Include="Program.cs" />
  </ItemGroup>
</Project>
"""

_ENTORNO_DOTNET = (
    "export HOME=/tmp DOTNET_CLI_HOME=/tmp DOTNET_NOLOGO=1 "
    "DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 "
    "DOTNET_gcServer=0 DOTNET_gcConcurrent=0 DOTNET_TieredPGO=0 "
    "DOTNET_EnableDiagnostics=0 DOTNET_EnableWriteXorExecute=0"
)
# Con el sistema de archivos de solo lectura, .NET no puede crear el semáforo
# de las migraciones de NuGet; si sus marcas ya existen, no lo necesita.
_MARCAS_NUGET = (
    "mkdir -p /tmp/.local/share/NuGet/Migrations && "
    "touch /tmp/.local/share/NuGet/Migrations/1 "
    "/tmp/.local/share/NuGet/Migrations/2"
)

ADAPTADORES = {
    "cpp": Adaptador(
        nombre="C++",
        imagen="gcc:14",
        archivo_fuente="main.cpp",
        compilar=(
            "g++", "-std=c++17", "-O2", "-Wall", "-Wextra",
            "/src/main.cpp", "-o", "/work/programa",
        ),
        ejecutar=("/work/programa",),
    ),
    "python": Adaptador(
        nombre="Python",
        imagen="python:3.13-slim-trixie",
        archivo_fuente="main.py",
        compilar=_sh(
            f"python -B -X utf8 -c {shlex.quote(_REVISION_PYTHON)} "
            "&& cp /src/main.py /work/main.py"
        ),
        ejecutar=("python", "-B", "-X", "utf8", "/work/main.py"),
    ),
    "java": Adaptador(
        nombre="Java",
        imagen="eclipse-temurin:21-jdk",
        archivo_fuente="Main.java",
        compilar=(
            "javac", "-encoding", "UTF-8", "-Xlint:all", "-d", "/work",
            "/src/Main.java",
        ),
        ejecutar=(
            "java", "-Xmx128m", "-Xss512k", "-XX:+UseSerialGC",
            "-XX:TieredStopAtLevel=1", "-Xshare:auto",
            "-Dfile.encoding=UTF-8", "-cp", "/work", "Main",
        ),
        procesos=256,
        margen_segundos=1,
        segundos_compilacion=60,
        memoria_compilacion_mb=768,
    ),
    "csharp": Adaptador(
        nombre="C#",
        imagen="mcr.microsoft.com/dotnet/sdk:8.0",
        archivo_fuente="Program.cs",
        archivos_extra=(("programa.csproj", _PROYECTO_CSHARP),),
        compilar=_sh(
            f"{_ENTORNO_DOTNET} && {_MARCAS_NUGET} && dotnet build /src/programa.csproj "
            "-c Release -o /work -p:BaseIntermediateOutputPath=/tmp/obj/ "
            "-p:UseSharedCompilation=false -nodeReuse:false -nologo -v q "
            "-clp:NoSummary"
        ),
        ejecutar=_sh(f"{_ENTORNO_DOTNET} && exec dotnet /work/programa.dll"),
        mensajes_en_salida=True,
        ignorar_lineas=("An issue was encountered verifying workloads",),
        procesos=512,
        margen_segundos=1,
        segundos_compilacion=180,
        memoria_compilacion_mb=1536,
        archivo_compilacion_mb=1024,
        tmp_compilacion_mb=512,
    ),
    "pascal": Adaptador(
        nombre="Pascal",
        imagen="evaluador-pascal:1",
        archivo_fuente="main.pas",
        compilar=_sh(
            "fpc -vew -FU/tmp -o/work/programa /src/main.pas 1>&2"
        ),
        ejecutar=("/work/programa",),
        ignorar_lineas=(
            "Free Pascal Compiler", "Copyright (c)", "Target OS:", "Compiling ",
            "Error: /usr/bin/ppcx64", "Fatal: Compilation aborted",
        ),
    ),
}

LENGUAJES = {clave: a.nombre for clave, a in ADAPTADORES.items()}
