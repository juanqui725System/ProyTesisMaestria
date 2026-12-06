"""Cálculo de los indicadores del panel docente."""

import unittest
from datetime import datetime, timedelta, timezone

try:
    import test_api
    from api.modelos import (
        Analisis, Entrega, Evaluacion, Hallazgo, Observacion, ResultadoCaso,
        Retroalimentacion, Usuario,
    )
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasPanel(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)
        with self.Sesion() as bd:
            self.ids = {u.codigo: u.id for u in bd.query(Usuario)}

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)

    def agregar(self, codigo, intento, superados=2, estado="evaluada",
                reglas=(), retro=None, horas=2, enviada=None):
        enviada = enviada or datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
        with self.Sesion() as bd:
            entrega = Entrega(
                usuario_id=self.ids[codigo], practica_id=self.practica,
                lenguaje="cpp", codigo="x", intento=intento, estado=estado,
                enviada=enviada)
            evaluacion = Evaluacion(
                estado=estado, casos_totales=2, casos_superados=superados,
                iniciada=enviada)
            if estado == "evaluada":
                if superados < 2:
                    evaluacion.resultados = [ResultadoCaso(
                        caso_id=1, veredicto="salida_incorrecta",
                        salida_obtenida="", errores="", segundos=0.1)]
                evaluacion.analisis = Analisis(
                    estado="completo", total_alertas=len(reglas), hallazgos=[
                        Hallazgo(linea=1, columna=1, severidad="style",
                                 regla=r, mensaje=r) for r in reglas])
            if retro:
                estado_retro, valoraciones = retro
                evaluacion.retroalimentacion = Retroalimentacion(
                    estado=estado_retro,
                    publicada=enviada + timedelta(hours=horas)
                    if estado_retro == "publicada" else None,
                    observaciones=[Observacion(
                        origen="ia", tipo="calidad", linea=0, explicacion="e",
                        sugerencia="s", valoracion=v) for v in valoraciones])
            entrega.evaluaciones = [evaluacion]
            bd.add(entrega)
            bd.commit()
            return entrega.id

    def panel(self, consulta=""):
        respuesta = self.cliente.get(f"/panel{consulta}", headers=self.docente)
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        return respuesta.json()

    def test_sin_entregas_no_inventa_ceros(self):
        datos = self.panel()
        self.assertEqual(datos["entregas"], 0)
        for campo in ("porcentaje_sin_fallos", "porcentaje_casos",
                      "alertas_promedio", "horas_mediana",
                      "porcentaje_correctas"):
            self.assertIsNone(datos[campo], campo)

    def test_indicadores(self):
        self.agregar("est-001", 1, superados=0, reglas=("a", "a", "b"),
                     retro=("publicada", ["correcta", "incorrecta"]), horas=2)
        self.agregar("est-001", 2, retro=("publicada", ["correcta"]), horas=4)
        self.agregar("est-002", 1, superados=1, reglas=("a",),
                     retro=("borrador", ["incorrecta"]))
        self.agregar("est-002", 2, superados=0, estado="no_compila")
        self.agregar("est-002", 3, superados=0, estado="error_sistema")
        datos = self.panel()
        self.assertEqual(datos["entregas"], 5)
        self.assertEqual(datos["estudiantes"], 2)
        self.assertEqual(datos["fallos_sistema"], 1)
        self.assertEqual(datos["porcentaje_sin_fallos"], 80.0)
        # 0 %, 100 %, 50 % y 0 %; el fallo del sistema no cuenta.
        self.assertEqual(datos["porcentaje_casos"], 37.5)
        self.assertEqual(datos["analizadas"], 3)
        self.assertEqual(datos["alertas_promedio"], 1.3)
        self.assertEqual(datos["publicadas"], 2)
        self.assertEqual(datos["horas_mediana"], 3.0)
        # La valoración del borrador no cuenta todavía.
        self.assertEqual(datos["observaciones_valoradas"], 3)
        self.assertEqual(datos["porcentaje_correctas"], 66.7)
        self.assertEqual(datos["por_revisar"], 1)
        self.assertEqual(datos["pendientes"][0]["estudiante"], "est-002")
        practica = datos["practicas"][0]
        self.assertEqual(
            (practica["resolvieron"], practica["estudiantes"]), (1, 2))
        self.assertEqual(datos["errores"]["reglas"][0],
                         {"clave": "a", "entregas": 2, "estudiantes": 2})
        veredictos = {v["clave"]: v for v in datos["errores"]["veredictos"]}
        self.assertEqual(veredictos["salida_incorrecta"]["entregas"], 2)
        self.assertEqual(veredictos["no_compila"]["estudiantes"], 1)

    def test_no_cuenta_las_entregas_del_docente(self):
        self.agregar("docente", 1)
        self.assertEqual(self.panel()["entregas"], 0)

    def test_filtro_de_fechas_en_hora_de_bolivia(self):
        # 20 de noviembre a las 22:00 en Bolivia = 21 a las 02:00 UTC.
        self.agregar("est-001", 1, enviada=datetime(
            2026, 11, 21, 2, tzinfo=timezone.utc))
        self.assertEqual(
            self.panel("?desde=2026-11-20&hasta=2026-11-20")["entregas"], 1)
        self.assertEqual(self.panel("?desde=2026-11-21")["entregas"], 0)
        invertido = self.cliente.get(
            "/panel?desde=2026-11-22&hasta=2026-11-20", headers=self.docente)
        self.assertEqual(invertido.status_code, 422)

    def mi_panel(self, cabecera):
        return self.cliente.get("/mi-panel", headers=cabecera).json()

    def test_panel_del_estudiante_solo_con_lo_propio(self):
        self.agregar("est-001", 1, superados=1, reglas=("a",),
                     retro=("borrador", ["correcta"]))
        self.agregar("est-002", 1, superados=0, reglas=("ajena",),
                     retro=("publicada", ["correcta"]))
        datos = self.mi_panel(self.estudiante)
        self.assertEqual(datos["entregas"], 1)
        self.assertEqual(datos["resueltas"], 0)
        practica = datos["practicas"][0]
        self.assertEqual(
            (practica["estado"], practica["mejor"], practica["casos"]),
            ("en_curso", 1, 2))
        # El borrador propio no se ve, ni nada del compañero.
        self.assertEqual(datos["retroalimentaciones"], [])
        self.assertEqual(datos["errores"]["reglas"],
                         [{"clave": "a", "entregas": 1}])

        numero = self.agregar(
            "est-001", 2, retro=("publicada", ["correcta"]))
        datos = self.mi_panel(self.estudiante)
        self.assertEqual(datos["practicas"][0]["estado"], "resuelta")
        self.assertEqual(
            datos["retroalimentaciones"][0]["entrega"], numero)
        self.assertEqual(datos["recientes"][0]["intento"], 2)

    def test_practica_oculta_no_aparece_en_el_panel_del_estudiante(self):
        self.agregar("est-001", 1)
        datos = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).json()
        del datos["id"], datos["tiene_entregas"]
        self.cliente.put(
            f"/practicas/{self.practica}", headers=self.docente,
            json={**datos, "publicada": False}).raise_for_status()
        panel = self.mi_panel(self.estudiante)
        self.assertEqual(
            (panel["publicadas"], panel["entregas"], panel["recientes"]),
            (0, 0, []))

    def test_filtro_de_grupo_y_permisos(self):
        self.agregar("est-001", 1)
        self.assertEqual(self.panel("?grupo_id=99")["entregas"], 0)
        respuesta = self.cliente.get("/panel", headers=self.estudiante)
        self.assertEqual(respuesta.status_code, 403)


if __name__ == "__main__":
    unittest.main()
