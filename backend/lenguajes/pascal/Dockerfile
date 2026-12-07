# Compilador Free Pascal para evaluar entregas en Pascal. Versión fija para que
# los resultados sean comparables durante la investigación.
#   docker build -t evaluador-pascal:1 lenguajes/pascal
FROM debian:trixie-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends fp-compiler \
 && rm -rf /var/lib/apt/lists/*
