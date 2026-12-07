"""Proveedor Gemini: formato de la petición y de la respuesta."""

import json
import os
import unittest
from unittest.mock import MagicMock, patch

try:
    from ia import claude, gemini, proveedor
    DISPONIBLE = True
except ImportError:
    DISPONIBLE = False

DATOS = {"enunciado": "Suma.", "lenguaje": "cpp", "codigo": "int main(){}",
         "estado": "evaluada", "casos": [], "mensajes_compilacion": "",
         "analisis": None}
INFORME = {"resumen": "Bien.", "fortalezas": "Claro.", "observaciones": []}


def respuesta(estado=200, cuerpo=None, texto=None):
    falsa = MagicMock(status_code=estado)
    falsa.text = json.dumps(cuerpo or {})
    falsa.json.return_value = cuerpo or {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"text": texto if texto is not None else json.dumps(INFORME)}]}}],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 5,
                          "thoughtsTokenCount": 3},
        "modelVersion": "gemini-prueba",
    }
    return falsa


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasGemini(unittest.TestCase):
    def setUp(self):
        entorno = patch.dict(os.environ, {"GEMINI_API_KEY": "clave-falsa",
                                          "PROVEEDOR_IA": "gemini"})
        entorno.start()
        self.addCleanup(entorno.stop)

    def test_devuelve_el_mismo_formato_que_claude(self):
        with patch.object(gemini.httpx, "post", return_value=respuesta()) as post:
            resultado = proveedor.generar(DATOS)
        self.assertEqual(resultado["informe"]["resumen"], "Bien.")
        self.assertEqual(resultado["modelo"], "gemini-prueba")
        self.assertEqual(resultado["tokens_entrada"], 10)
        self.assertEqual(resultado["tokens_salida"], 8)
        enviado = post.call_args
        self.assertEqual(enviado.kwargs["headers"]["x-goog-api-key"], "clave-falsa")
        self.assertIn("gemini", enviado.args[0])
        self.assertEqual(
            enviado.kwargs["json"]["generationConfig"]["responseMimeType"],
            "application/json")

    def test_el_proveedor_se_elige_por_configuracion(self):
        self.assertEqual(proveedor.nombre(), "gemini")
        with patch.dict(os.environ, {"PROVEEDOR_IA": "claude"}):
            self.assertEqual(proveedor.nombre(), "claude")
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertFalse(proveedor.configurada())

    def test_limite_y_clave_invalida_son_temporales(self):
        for estado in (401, 403, 429, 503):
            with patch.object(gemini.httpx, "post",
                              return_value=respuesta(estado)):
                with self.assertRaises(claude.ErrorTemporal):
                    proveedor.generar(DATOS)

    def test_respuesta_que_no_cumple_el_formato_es_un_fallo(self):
        with patch.object(gemini.httpx, "post",
                          return_value=respuesta(texto='{"resumen": 1}')):
            with self.assertRaises(ValueError):
                proveedor.generar(DATOS)

    def test_respuesta_bloqueada_es_un_fallo(self):
        bloqueada = respuesta(cuerpo={"promptFeedback": {"blockReason": "SAFETY"}})
        with patch.object(gemini.httpx, "post", return_value=bloqueada):
            with self.assertRaises(ValueError):
                proveedor.generar(DATOS)


if __name__ == "__main__":
    unittest.main()
