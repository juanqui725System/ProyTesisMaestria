"""Limita los intentos fallidos de ingreso y de registro.

Cuenta en memoria: se reinicia al reiniciar la API y sirve para un solo proceso.
Detrás de un servidor intermedio la dirección IP es la misma para todos, por eso
se limita por cuenta o por función y no por dirección.
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException


class Limitador:
    def __init__(self, maximo, segundos):
        self.maximo = maximo
        self.segundos = segundos
        self._fallos = defaultdict(deque)
        self._cerrojo = threading.Lock()

    def _vigentes(self, clave):
        limite = time.monotonic() - self.segundos
        fallos = self._fallos[clave]
        while fallos and fallos[0] < limite:
            fallos.popleft()
        return fallos

    def comprobar(self, clave):
        with self._cerrojo:
            if len(self._vigentes(clave)) >= self.maximo:
                raise HTTPException(
                    429, "Demasiados intentos. Espera unos minutos.")

    def fallo(self, clave):
        with self._cerrojo:
            self._vigentes(clave).append(time.monotonic())

    def acierto(self, clave):
        with self._cerrojo:
            self._fallos.pop(clave, None)

    def reiniciar(self):
        with self._cerrojo:
            self._fallos.clear()


# Cinco claves erradas por cuenta cada diez minutos.
ingresos = Limitador(maximo=5, segundos=600)
# Códigos de inscripción erróneos, entre todos los visitantes.
inscripciones = Limitador(maximo=20, segundos=600)
