"""Pruebas que no necesitan Docker."""

import unittest
from pathlib import Path

from evaluador.contenedor import Resultado, argumentos_docker
from evaluador.evaluacion import cargar_practica, clasificar, normalizar

RAIZ = Path(__file__).resolve().parent.parent


def resultado(**cambios):
    base = dict(codigo=0, salida="6\n", errores="", segundos=0.5,
                tiempo_agotado=False, salida_excedida=False)
    base.update(cambios)
    return Resultado(**base)


class PruebasEvaluacion(unittest.TestCase):
    def test_normalizar_ignora_espacios_finales(self):
        self.assertEqual(normalizar("6  \r\n\n"), "6")

    def test_normalizar_conserva_espacios_iniciales(self):
        self.assertNotEqual(normalizar(" 6"), normalizar("6"))

    def test_veredictos(self):
        casos = [
            (resultado(), "correcto"),
            (resultado(salida="5\n"), "salida_incorrecta"),
            (resultado(codigo=139), "error_de_ejecucion"),
            (resultado(codigo=137, tiempo_agotado=True), "tiempo_agotado"),
            (resultado(codigo=137, salida_excedida=True), "salida_excesiva"),
        ]
        for entrada, esperado in casos:
            with self.subTest(esperado):
                self.assertEqual(clasificar(entrada, "6\n"), esperado)

    def test_contenedor_aislado(self):
        args = argumentos_docker("x", "gcc:14", ("/work/programa",), [], 256, 2)
        texto = " ".join(args)
        for opcion in ("--network none", "--memory 256m", "--pids-limit 64",
                       "--cap-drop ALL", "--read-only", "--user 65534:65534"):
            self.assertIn(opcion, texto)

    def test_practica_de_ejemplo_es_valida(self):
        practica = cargar_practica(RAIZ / "practicas" / "suma" / "practica.json")
        self.assertEqual(len(practica["casos"]), 4)


if __name__ == "__main__":
    unittest.main()
