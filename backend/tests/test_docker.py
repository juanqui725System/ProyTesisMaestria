"""Pruebas reales con Docker. Se omiten si falta la imagen gcc:14."""

import json
import tempfile
import unittest
from pathlib import Path

from evaluador import analisis, contenedor
from evaluador.evaluacion import evaluar

RAIZ = Path(__file__).resolve().parent.parent
SUMA = RAIZ / "practicas" / "suma"


def hay_imagen():
    try:
        contenedor.verificar_imagen("gcc:14")
        return True
    except contenedor.ErrorDelSistema:
        return False


# Cada programa intenta algo prohibido y muestra BLOQUEADO si no lo consigue.
SIN_RED = r"""
#include <arpa/inet.h>
#include <sys/socket.h>
#include <cstdio>
int main() {
    int s = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in d{};
    d.sin_family = AF_INET;
    d.sin_port = htons(80);
    inet_pton(AF_INET, "1.1.1.1", &d.sin_addr);
    bool conecta = s >= 0 && connect(s, (sockaddr*)&d, sizeof d) == 0;
    puts(conecta ? "PERMITIDO" : "BLOQUEADO");
}
"""

SIN_ESCRITURA = r"""
#include <cstdio>
int main() {
    bool escribe = fopen("/etc/prueba", "w") || fopen("/work/prueba", "w")
                   || fopen("/prueba", "w");
    puts(escribe ? "PERMITIDO" : "BLOQUEADO");
}
"""

SIN_ADMINISTRADOR = r"""
#include <unistd.h>
#include <cstdio>
int main() {
    bool admin = getuid() == 0 || setuid(0) == 0;
    puts(admin ? "PERMITIDO" : "BLOQUEADO");
}
"""

LIMITE_PROCESOS = r"""
#include <unistd.h>
#include <cstdio>
int main() {
    for (int i = 0; i < 200; i++) {
        pid_t p = fork();
        if (p < 0) { puts("BLOQUEADO"); return 0; }
        if (p == 0) { sleep(1); _exit(0); }
    }
    puts("PERMITIDO");
}
"""

EXCESO_MEMORIA = r"""
#include <cstdio>
#include <cstdlib>
#include <cstring>
int main() {
    for (int i = 0; i < 64; i++) {
        void* p = malloc(16 * 1024 * 1024);
        if (!p) return 1;
        memset(p, 1, 16 * 1024 * 1024);
        volatile char c = ((char*)p)[0];
        (void)c;
    }
    puts("PERMITIDO");
}
"""

EXCESO_SALIDA = r"""
#include <cstdio>
int main() { while (true) puts("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"); }
"""


@unittest.skipUnless(hay_imagen(), "Docker o la imagen gcc:14 no están disponibles")
class PruebasDocker(unittest.TestCase):
    def evaluar_codigo(self, codigo):
        with tempfile.TemporaryDirectory() as carpeta:
            fuente = Path(carpeta, "prueba.cpp")
            fuente.write_text(codigo, encoding="utf-8")
            practica = Path(carpeta, "practica.json")
            practica.write_text(json.dumps({
                "titulo": "Seguridad",
                "lenguaje": "cpp",
                "casos": [{"nombre": "intento", "entrada": "",
                           "salida": "BLOQUEADO\n"}],
            }), encoding="utf-8")
            informe = evaluar(practica, fuente)
        self.assertEqual(informe["estado"], "evaluada",
                         informe["compilacion"]["mensajes"])
        return informe["casos"][0]

    def test_ejemplos(self):
        esperado = {"correcto": 4, "error_logico": 1, "bucle_infinito": 0}
        for nombre, superados in esperado.items():
            with self.subTest(nombre):
                informe = evaluar(SUMA / "practica.json",
                                  SUMA / "ejemplos" / f"{nombre}.cpp")
                self.assertEqual(informe["casos_superados"], superados)

    def test_no_compila(self):
        informe = evaluar(SUMA / "practica.json",
                          SUMA / "ejemplos" / "no_compila.cpp")
        self.assertEqual(informe["estado"], "no_compila")

    def test_sin_red(self):
        self.assertEqual(self.evaluar_codigo(SIN_RED)["veredicto"], "correcto")

    def test_sin_escritura(self):
        self.assertEqual(self.evaluar_codigo(SIN_ESCRITURA)["veredicto"], "correcto")

    def test_sin_administrador(self):
        self.assertEqual(self.evaluar_codigo(SIN_ADMINISTRADOR)["veredicto"], "correcto")

    def test_limite_de_procesos(self):
        self.assertEqual(self.evaluar_codigo(LIMITE_PROCESOS)["veredicto"], "correcto")

    def test_limite_de_memoria(self):
        caso = self.evaluar_codigo(EXCESO_MEMORIA)
        self.assertEqual(caso["veredicto"], "error_de_ejecucion", caso)

    def test_limite_de_salida(self):
        caso = self.evaluar_codigo(EXCESO_SALIDA)
        self.assertEqual(caso["veredicto"], "salida_excesiva")
        self.assertLessEqual(len(caso["salida_obtenida"]), contenedor.LIMITE_SALIDA)


def hay_analizador():
    try:
        contenedor.verificar_imagen(analisis.IMAGEN)
        return True
    except contenedor.ErrorDelSistema:
        return False


CON_DEFECTOS = r"""
int doble(int n) { int sin_uso; return n * 2; }
int main() {
    int a[3];
    a[3] = 1;
    int x;
    if (doble(2) > 1 && doble(3) > 1) return x;
    return 0;
}
"""


@unittest.skipUnless(hay_analizador(), "Falta la imagen evaluador-analisis")
class PruebasAnalisis(unittest.TestCase):
    def analizar_codigo(self, codigo):
        with tempfile.TemporaryDirectory() as carpeta:
            fuente = Path(carpeta, "prueba.cpp")
            fuente.write_text(codigo, encoding="utf-8")
            return analisis.analizar("cpp", fuente)

    def test_detecta_defectos_y_mide_complejidad(self):
        informe = self.analizar_codigo(CON_DEFECTOS)
        reglas = {h["regla"] for h in informe["hallazgos"]}
        for regla in ("unusedVariable", "arrayIndexOutOfBounds", "uninitvar"):
            self.assertIn(regla, reglas)
        self.assertEqual(informe["complejidad_maxima"], 3)
        self.assertEqual(informe["total_funciones"], 2)

    def test_codigo_limpio(self):
        informe = analisis.analizar("cpp", SUMA / "ejemplos" / "correcto.cpp")
        self.assertEqual(informe["total_alertas"], 0)

    def test_comentarios_no_silencian_alertas(self):
        informe = self.analizar_codigo(
            "int main() {\n// cppcheck-suppress unusedVariable\nint x;\n}\n")
        self.assertEqual(informe["total_alertas"], 1)


if __name__ == "__main__":
    unittest.main()
