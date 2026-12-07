"""Exportación de datos: contenido, anonimato y permisos."""

import csv
import io
import unittest

try:
    import test_api
    from api import consentimiento
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


def leer(respuesta):
    texto = respuesta.content.decode("utf-8")
    assert texto.startswith("﻿"), "falta la marca para Excel"
    return list(csv.DictReader(io.StringIO(texto[1:])))


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasExportar(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    enviar = lambda self: test_api.PruebasApi.enviar(self)
    evaluar_pendiente = lambda self, *a, **k: \
        test_api.PruebasApi.evaluar_pendiente(self, *a, **k)

    def exportar(self, que, cabecera=None, curso=None):
        return self.cliente.get(
            f"/exportar/{que}?curso_id={curso or self.curso}",
            headers=cabecera or self.docente)

    def evaluar(self, estado="evaluada", superados=None):
        if superados is None:  # supera todos los casos de la práctica
            superados = len(self.cliente.get(
                f"/practicas/{self.practica}", headers=self.docente
            ).json()["casos"])
        self.enviar()
        self.evaluar_pendiente(return_value={
            "estado": estado, "compilacion": {"mensajes": ""},
            "casos_superados": superados, "segundos_totales": 1.5, "casos": [],
        })

    def test_entregas_trae_una_fila_por_entrega_con_sus_medidas(self):
        self.evaluar()
        respuesta = self.exportar("entregas")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("text/csv", respuesta.headers["content-type"])
        self.assertIn("attachment", respuesta.headers["content-disposition"])
        filas = leer(respuesta)
        self.assertEqual(len(filas), 1)
        fila = filas[0]
        self.assertEqual(fila["estudiante"], "est-001")
        self.assertEqual(fila["condicion"], "experimental")
        self.assertEqual(fila["condicion_cod"], "1")
        self.assertEqual(fila["compila"], "1")
        self.assertEqual(fila["intento"], "1")
        self.assertEqual(fila["fallos_sistema"], "0")
        self.assertNotEqual(fila["porcentaje_casos"], "")

    def test_formato_para_excel_en_espanol(self):
        self.evaluar()
        respuesta = self.cliente.get(
            f"/exportar/entregas?curso_id={self.curso}&formato=excel",
            headers=self.docente)
        encabezado, fila = respuesta.content.decode("utf-8-sig").splitlines()[:2]
        self.assertIn("estudiante;paralelo;condicion", encabezado)
        self.assertEqual(len(encabezado.split(";")), len(fila.split(";")))
        self.assertIn("100,0", fila)  # decimales con coma
        self.assertNotIn("100.0", fila)
        # El formato estándar sigue con coma y punto.
        estandar = self.exportar("entregas").content.decode("utf-8-sig")
        self.assertIn("estudiante,paralelo", estandar)
        self.assertIn("100.0", estandar)

    def test_lo_no_medido_queda_vacio_y_no_en_cero(self):
        self.enviar()  # todavía sin evaluar
        fila = leer(self.exportar("entregas"))[0]
        self.assertEqual(fila["compila"], "")
        self.assertEqual(fila["casos_superados"], "")
        self.assertEqual(fila["alertas"], "")

    def test_no_incluye_datos_personales(self):
        self.enviar()
        codigo = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": self.paralelo}).json()["codigo"]
        self.cliente.post("/registro", json={
            "correo": "ana@correo.com", "clave": "clave-segura",
            "nombres": "Ana", "apellidos": "Pérez Quispe", "apodo": "Anita",
            "codigo_inscripcion": codigo, "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION})
        for que in ("entregas", "estudiantes"):
            texto = self.exportar(que).content.decode("utf-8")
            for dato in ("ana@correo.com", "Pérez", "Quispe", "Anita", "Ana,"):
                self.assertNotIn(dato, texto, que)
        codigos = {f["estudiante"] for f in leer(self.exportar("estudiantes"))}
        self.assertEqual(len(codigos), 3)  # est-001, est-002 y la nueva cuenta

    def test_estudiantes_incluye_a_quien_no_entrego(self):
        self.evaluar()
        filas = {f["estudiante"]: f for f in leer(self.exportar("estudiantes"))}
        self.assertEqual(filas["est-001"]["entregas"], "1")
        self.assertEqual(filas["est-001"]["practicas_resueltas"], "1")
        self.assertEqual(filas["est-002"]["entregas"], "0")
        self.assertEqual(filas["est-002"]["intentos_promedio"], "")

    def test_un_texto_no_se_convierte_en_formula(self):
        self.cliente.patch(f"/grupos/{self.paralelo}", headers=self.docente,
                           json={"nombre": "=1+1"})
        self.enviar()
        self.assertEqual(leer(self.exportar("entregas"))[0]["paralelo"], "'=1+1")

    def test_un_docente_ajeno_no_exporta_el_curso(self):
        self.cliente.post("/docentes", headers=self.docente, json={
            "correo": "otro@univ.edu", "nombres": "Luis", "apellidos": "Rojas",
            "clave": "clave-docente"})
        ajeno = self.acceder("otro@univ.edu", "clave-docente")
        for que in ("entregas", "estudiantes"):
            self.assertEqual(self.exportar(que, ajeno).status_code, 404)

    def test_el_estudiante_no_puede_exportar(self):
        for que in ("entregas", "estudiantes"):
            self.assertEqual(
                self.exportar(que, self.estudiante).status_code, 403)

    def test_un_docente_con_un_paralelo_exporta_solo_el_suyo(self):
        self.enviar()
        paralelo_b = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": "B", "tipo": "control"}
        ).json()["id"]
        self.cliente.post("/estudiantes", headers=self.docente, json={
            "codigo": "est-b1", "clave": "clave-estudiante",
            "grupo_id": paralelo_b})
        self.cliente.post("/docentes", headers=self.docente, json={
            "correo": "luis@univ.edu", "nombres": "Luis", "apellidos": "Rojas",
            "clave": "clave-docente"})
        self.cliente.post(
            f"/cursos/{self.curso}/docentes", headers=self.docente,
            json={"usuario": "luis@univ.edu", "grupos": [paralelo_b]})
        luis = self.acceder("luis@univ.edu", "clave-docente")
        self.assertEqual(leer(self.exportar("entregas", luis)), [])
        self.assertEqual(
            [f["estudiante"] for f in leer(self.exportar("estudiantes", luis))],
            ["est-b1"])
        self.assertEqual(len(leer(self.exportar("entregas"))), 1)


if __name__ == "__main__":
    unittest.main()
