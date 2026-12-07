# Herramientas de análisis estático, con versiones fijas para que los resultados
# sean comparables durante la investigación. Al cambiarlas, cambia la etiqueta.
#   docker build -t evaluador-analisis:2 analisis
FROM python:3.13-slim-trixie

RUN apt-get update \
 && apt-get install -y --no-install-recommends cppcheck=2.17.1-2 \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir lizard==1.26.1 ruff==0.17.6

COPY analizar.py /opt/analizar.py
