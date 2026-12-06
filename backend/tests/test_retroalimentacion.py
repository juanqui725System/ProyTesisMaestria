"""Retroalimentación con IA, sin llamar a la API real."""

import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

try:
    from api import retro, trabajador
    from api.configuracion import cargar_entorno
    from ia import claude
    from ia.contexto import construir_mensaje, quitar_comentarios
    # Se importa el módulo, no la clase, para no ejecutar dos veces sus pruebas.
    import test_api
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False

INFORME = {
    "resumen": "Vas bien.", "fortalezas": "Compila.",
    "observaciones": [
        {"tipo": "error_logico", "linea": 3, "explicacion": "Primera.",
         "sugerencia": "Revisa el ciclo."},
        {"tipo": "calidad", "linea": 0, "explicacion": "Segunda.",
         "sugerencia": "Usa nombres claros."},
    ],
}
RESPUESTA = {"informe": INFORME, "modelo": "modelo-de-prueba",
             "tokens_entrada": 100, "tokens_salida": 50, "segundos": 1.5}


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasRevision(unittest.TestCase):
    # Reutiliza el montaje de las pruebas de la API sin repetir sus pruebas.
    def setUp(self):
        test_api.PruebasApi.setUp(self)

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    enviar = lambda self: test_api.PruebasApi.enviar(self)

    def evaluar(self):
        numero = self.enviar()["id"]
        informe = {
            "estado": "evaluada", "compilacion": {"mensajes": ""},
            "casos_superados": 1, "segundos_totales": 1.0,
            "casos": [
                {"veredicto": "correcto", "salida_obtenida": "3",
                 "errores": "", "segundos": 0.1},
                {"veredicto": "salida_incorrecta", "salida_obtenida": "SECRETA",
                 "errores": "", "segundos": 0.1},
            ],
        }
        with patch.object(trabajador, "evaluar_practica", return_value=informe), \
                patch.object(trabajador, "crear_analisis", return_value=None):
            with self.Sesion() as bd:
                trabajador.evaluar_entrega(bd, trabajador.tomar_pendiente(bd))
        return numero

    def generar(self, **simulacion):
        simulacion = simulacion or {"return_value": RESPUESTA}
        with patch.object(claude, "generar", **simulacion) as falso:
            with self.Sesion() as bd:
                retro.generar(bd, retro.tomar_pendiente(bd))
        return falso

    def ver(self, numero, cabecera):
        datos = self.cliente.get(f"/entregas/{numero}", headers=cabecera).json()
        return datos["evaluacion"]["retroalimentacion"]

    def revision(self, borrador, publicar=True, valoraciones=("correcta",) * 2):
        observaciones = [
            {**{c: o[c] for c in ("id", "tipo", "linea", "explicacion",
                                  "sugerencia")}, "valoracion": v}
            for o, v in zip(borrador["observaciones"], valoraciones)
        ]
        return {"resumen": borrador["resumen"], "fortalezas": "",
                "observaciones": observaciones, "publicar": publicar}

    def guardar(self, borrador, datos, cabecera=None):
        return self.cliente.put(
            f"/retroalimentaciones/{borrador['id']}", json=datos,
            headers=cabecera or self.docente)

    def test_no_se_envian_datos_ocultos_ni_identidad(self):
        self.evaluar()
        datos = self.generar().call_args.args[0]
        mensaje = construir_mensaje(datos)
        self.assertNotIn("SECRETA", mensaje)
        self.assertNotIn("7 8", mensaje)
        self.assertNotIn("est-001", mensaje)

    def test_el_estudiante_no_ve_el_borrador(self):
        numero = self.evaluar()
        self.assertEqual(
            self.ver(numero, self.estudiante), {"estado": "en_revision"})
        self.generar()
        self.assertEqual(
            self.ver(numero, self.estudiante), {"estado": "en_revision"})
        self.assertEqual(self.ver(numero, self.docente)["estado"], "borrador")

    def test_publicar_exige_valorar_cada_observacion(self):
        numero = self.evaluar()
        self.generar()
        borrador = self.ver(numero, self.docente)
        sin_valorar = self.revision(borrador, valoraciones=("correcta", None))
        self.assertEqual(self.guardar(borrador, sin_valorar).status_code, 422)
        incompleta = self.revision(borrador)
        incompleta["observaciones"].pop()
        self.assertEqual(self.guardar(borrador, incompleta).status_code, 409)

    def test_publicacion_oculta_lo_incorrecto_y_conserva_el_original(self):
        numero = self.evaluar()
        self.generar()
        borrador = self.ver(numero, self.docente)
        datos = self.revision(borrador, valoraciones=("correcta", "incorrecta"))
        datos["observaciones"][0]["explicacion"] = "Corregida por el docente."
        datos["observaciones"].append(
            {"tipo": "buena_practica", "linea": 1, "explicacion": "Mía."})
        self.assertEqual(self.guardar(borrador, datos).status_code, 204)

        alumno = self.ver(numero, self.estudiante)
        self.assertEqual(
            [o["explicacion"] for o in alumno["observaciones"]],
            ["Corregida por el docente.", "Mía."])
        self.assertNotIn("modelo", alumno)
        self.assertIsNotNone(alumno["publicada"])
        with self.Sesion() as bd:
            guardada = bd.get(retro.Retroalimentacion, borrador["id"])
            self.assertEqual(guardada.informe_ia, INFORME)
            self.assertEqual(
                guardada.observaciones[0].explicacion_ia, "Primera.")
        # Lo publicado ya no cambia.
        self.assertEqual(self.guardar(borrador, datos).status_code, 409)

    def test_guardar_sin_publicar_no_duplica_observaciones_propias(self):
        numero = self.evaluar()
        self.generar()
        borrador = self.ver(numero, self.docente)
        datos = self.revision(borrador, publicar=False,
                              valoraciones=(None, None))
        datos["observaciones"].append(
            {"tipo": "calidad", "linea": 0, "explicacion": "Mía."})
        for _ in range(2):
            self.assertEqual(self.guardar(borrador, datos).status_code, 204)
        despues = self.ver(numero, self.docente)
        self.assertEqual(len(despues["observaciones"]), 3)
        self.assertEqual(despues["estado"], "borrador")

    def test_estudiante_no_puede_revisar_ni_pedir(self):
        numero = self.evaluar()
        self.generar()
        borrador = self.ver(numero, self.docente)
        respuesta = self.guardar(
            borrador, self.revision(borrador), self.estudiante)
        self.assertEqual(respuesta.status_code, 403)
        pedido = self.cliente.post(
            f"/entregas/{numero}/retroalimentacion", headers=self.estudiante)
        self.assertEqual(pedido.status_code, 403)

    def test_fallo_temporal_vuelve_a_la_cola(self):
        numero = self.evaluar()
        with self.assertRaises(claude.ErrorTemporal):
            self.generar(side_effect=claude.ErrorTemporal("sin red"))
        self.assertEqual(self.ver(numero, self.docente)["estado"], "pendiente")

    def test_fallo_definitivo_se_registra_y_se_puede_reintentar(self):
        numero = self.evaluar()
        self.generar(side_effect=ValueError("respuesta incompleta"))
        datos = self.ver(numero, self.docente)
        self.assertEqual(datos["estado"], "fallo")
        self.assertIn("incompleta", datos["fallo"])
        ruta = f"/entregas/{numero}/retroalimentacion"
        self.assertEqual(
            self.cliente.post(ruta, headers=self.docente).status_code, 202)
        self.assertEqual(
            self.cliente.post(ruta, headers=self.docente).status_code, 409)

    def test_grupo_de_control_no_recibe_ia(self):
        grupo = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": "C",
                  "tipo": "control"}).json()["id"]
        lista = self.cliente.get(
            f"/estudiantes?curso_id={self.curso}", headers=self.docente).json()
        numero = next(u["id"] for u in lista if u["codigo"] == "est-001")
        self.cliente.put(
            f"/cursos/{self.curso}/estudiantes/{numero}", headers=self.docente,
            json={"grupo_id": grupo}).raise_for_status()
        entrega = self.evaluar()
        self.assertIsNone(self.ver(entrega, self.docente))
        pedido = self.cliente.post(
            f"/entregas/{entrega}/retroalimentacion", headers=self.docente)
        self.assertEqual(pedido.status_code, 409)

    def test_filtro_por_revisar_y_limite_diario(self):
        self.evaluar()
        ruta = "/entregas?retroalimentacion=borrador"
        self.assertEqual(
            self.cliente.get(ruta, headers=self.docente).json(), [])
        self.generar()
        self.assertEqual(
            len(self.cliente.get(ruta, headers=self.docente).json()), 1)
        with self.Sesion() as bd, patch.dict(os.environ, IA_LIMITE_DIARIO="1"):
            self.assertTrue(retro.limite_alcanzado(bd))


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasContexto(unittest.TestCase):
    def test_quita_comentarios_sin_mover_lineas(self):
        codigo = ('// Ana Perez, registro 123\n/* otro\n nombre */\n'
                  'puts("// no es comentario");\n')
        limpio = quitar_comentarios(codigo)
        self.assertNotIn("Ana", limpio)
        self.assertNotIn("nombre", limpio)
        self.assertIn('"// no es comentario"', limpio)
        self.assertEqual(limpio.count("\n"), codigo.count("\n"))

    def test_archivo_env(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as carpeta, patch.dict(os.environ):
            os.environ.pop("PRUEBA_A", None)
            os.environ["PRUEBA_B"] = "sistema"
            archivo = Path(carpeta, ".env")
            archivo.write_text('# nota\nPRUEBA_A="valor"\nPRUEBA_B=archivo\n',
                               encoding="utf-8-sig")
            cargar_entorno(archivo)
            self.assertEqual(os.environ["PRUEBA_A"], "valor")
            self.assertEqual(os.environ["PRUEBA_B"], "sistema")


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasPeticion(unittest.TestCase):
    """El SDK real contra un servidor local que imita a la API."""

    DATOS = {"enunciado": "Suma.", "lenguaje": "cpp", "codigo": "int main(){}",
             "estado": "evaluada", "casos": [], "mensajes_compilacion": "",
             "analisis": None}

    def llamar(self, estado=200, motivo="end_turn", modelo=None):
        recibido = {}
        cuerpo = {
            "id": "msg_1", "type": "message", "role": "assistant",
            "model": "claude-opus-5-5", "stop_reason": motivo,
            "stop_sequence": None,
            "content": [{"type": "text", "text": json.dumps(INFORME)}],
            "usage": {"input_tokens": 100, "output_tokens": 50},
        }
        if estado != 200:
            cuerpo = {"type": "error", "error": {
                "type": "authentication_error", "message": "clave inválida"}}

        class Servidor(BaseHTTPRequestHandler):
            def do_POST(self):
                largo = int(self.headers["content-length"])
                recibido.update(json.loads(self.rfile.read(largo)))
                recibido["beta"] = self.headers.get("anthropic-beta", "")
                datos = json.dumps(cuerpo).encode()
                self.send_response(estado)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def log_message(self, *args):
                pass

        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        entorno = {
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{servidor.server_port}",
            "ANTHROPIC_API_KEY": "clave-de-prueba", "NO_PROXY": "127.0.0.1",
            "MODELO_IA": modelo or "",
        }
        with patch.dict(os.environ, entorno):
            return claude.generar(self.DATOS), recibido

    def test_peticion_y_respuesta(self):
        respuesta, enviado = self.llamar()
        self.assertEqual(respuesta["informe"], INFORME)
        self.assertEqual(respuesta["tokens_salida"], 50)
        self.assertEqual(enviado["model"], "claude-opus-5-5")
        self.assertEqual(enviado["output_config"]["effort"], "medium")
        self.assertEqual(
            enviado["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(enviado["fallbacks"], "default")
        self.assertIn("server-side-fallback-2026-07-01", enviado["beta"])

    def test_otro_modelo_sin_respaldo(self):
        _, enviado = self.llamar(modelo="claude-haiku-5-5")
        self.assertEqual(enviado["model"], "claude-haiku-5-5")
        self.assertNotIn("fallbacks", enviado)

    def test_rechazo_es_un_fallo(self):
        with self.assertRaises(ValueError):
            self.llamar(motivo="refusal")

    def test_clave_invalida_es_temporal(self):
        with self.assertRaises(claude.ErrorTemporal):
            self.llamar(estado=401)


if __name__ == "__main__":
    unittest.main()
