# Descarga y construye las imágenes de Docker de los lenguajes. Hace falta
# internet solo esta vez; después cada contenedor corre sin red.
# Desde la carpeta backend:  powershell -ExecutionPolicy Bypass -File .\lenguajes\construir.ps1
$ErrorActionPreference = "Stop"
docker pull python:3.13-slim-trixie
docker pull eclipse-temurin:21-jdk
docker pull mcr.microsoft.com/dotnet/sdk:8.0
docker build -t evaluador-pascal:1 lenguajes/pascal
docker images --format "{{.Repository}}:{{.Tag}} {{.Size}}"
