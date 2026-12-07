"""Nota del sistema (1.3.2) y su comparación con la del docente."""

import csv
import io
import unittest
from types import SimpleNamespace as Ns

try:
    import test_api
    from api import nota
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


def evaluacion(estado="evaluada", superados=4, totales=4, analisis="limpio"):
    medidas = {
        "limpio": dict(estado="completo", total_alertas=0,
                       complejidad_maxima=3, duplicacion=0.0),
        "sucio": dict(estado="completo", total_alertas=5,
                      complejidad_maxima=20, duplicacion=30.0),
        "medio": dict(estado="completo", total_alertas=1,
                      complejidad_maxima=15, duplicacion=17.5),
        "fallo": dict(estado="fallo", total_alertas=None,
                      complejidad_maxima=None, duplicacion=None),
        None: None,
    }[analisis]
    return Ns(estado=estado, casos_superados=superados, casos_totales=totales,
              analisis=Ns(**medidas) if medidas else None)


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasRubrica(unittest.TestCase):
    def test_los_puntos_suman_cien(self):
        self.assertEqual(sum(nota.PUNTOS.values()), 100)

    def test_codigo_perfecto(self):
        resultado = nota.calcular(evaluacion())
        self.assertEqual(resultado["total"], 100.0)
        self.assertTrue(resultado["completa"])

    def test_no_compila_es_cero(self):
        self.assertEqual(nota.calcular(evaluacion("no_compila"))["total"], 0.0)

    def test_solo_compilar_da_los_puntos_de_compilacion_y_calidad(self):
        resultado = nota.calcular(evaluacion(superados=0))
        self.assertEqual(resultado["total"], 40.0)

    def test_casos_parciales(self):
        resultado = nota.calcular(evaluacion(superados=2))
        self.assertEqual(resultado["total"], 70.0)  # 10 + 30 + 30

    def test_calidad_en_el_peor_caso(self):
        resultado = nota.calcular(evaluacion(analisis="sucio"))
        self.assertEqual(resultado["total"], 70.0)  # 10 + 60 + 0

    def test_calidad_intermedia(self):
        resultado = nota.calcular(evaluacion(analisis="medio"))
        # alertas 15*0.8=12 ; complejidad 10*0.5=5 ; duplicación 5*0.5=2.5
        self.assertEqual(resultado["criterios"]["alertas"]["puntos"], 12.0)
        self.assertEqual(resultado["criterios"]["complejidad"]["puntos"], 5.0)
        self.assertEqual(resultado["criterios"]["duplicacion"]["puntos"], 2.5)
        self.assertEqual(resultado["total"], 89.5)

    def test_sin_analisis_no_penaliza(self):
        for caso in ("fallo", None):
            resultado = nota.calcular(evaluacion(analisis=caso))
            self.assertEqual(resultado["total"], 100.0, caso)
            self.assertFalse(resultado["completa"])
            self.assertFalse(resultado["criterios"]["alertas"]["medido"])
        parcial = nota.calcular(evaluacion(superados=2, analisis="fallo"))
        self.assertEqual(parcial["total"], round(100 * 40 / 70, 1))

    def test_sin_resultado_no_hay_nota(self):
        self.assertIsNone(nota.calcular(None))
        self.assertIsNone(nota.calcular(evaluacion("error_sistema")))

    def test_practica_sin_casos_no_divide_por_cero(self):
        resultado = nota.calcular(evaluacion(superados=0, totales=0))
        self.assertEqual(resultado["criterios"]["casos"]["puntos"], 0.0)


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasNotaDocente(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    enviar = lambda self: test_api.PruebasApi.enviar(self)
    evaluar_pendiente = lambda self, *a, **k: \
        test_api.PruebasApi.evaluar_pendiente(self, *a, **k)

    def entrega_evaluada(self, superados=None):
        if superados is None:
            superados = len(self.cliente.get(
                f"/practicas/{self.practica}", headers=self.docente
            ).json()["casos"])
        numero = self.enviar()["id"]
        self.evaluar_pendiente(return_value={
            "estado": "evaluada", "compilacion": {"mensajes": ""},
            "casos_superados": superados, "segundos_totales": 1.0, "casos": [],
        })
        return numero

    def poner(self, numero, valor, cabecera=None):
        return self.cliente.put(
            f"/entregas/{numero}/nota", headers=cabecera or self.docente,
            json={"nota": valor})

    def ver(self, numero, cabecera=None):
        return self.cliente.get(
            f"/entregas/{numero}", headers=cabecera or self.docente).json()

    def test_el_sistema_oculta_su_nota_hasta_que_el_docente_pone_la_suya(self):
        numero = self.entrega_evaluada()
        antes = self.ver(numero)["nota"]
        self.assertIsNone(antes["sistema"])
        self.assertIsNone(antes["docente"])
        self.assertTrue(antes["se_puede_calificar"])
        respuesta = self.poner(numero, 80)
        self.assertEqual(respuesta.status_code, 200, respuesta.text)
        despues = self.ver(numero)["nota"]
        self.assertEqual(despues["docente"], 80)
        self.assertIsNotNone(despues["sistema"]["total"])
        self.assertEqual(despues["version"], nota.VERSION)
        # Si el docente la borra, vuelve a ocultarse.
        self.poner(numero, None)
        self.assertIsNone(self.ver(numero)["nota"]["sistema"])

    def test_el_estudiante_nunca_ve_notas(self):
        numero = self.entrega_evaluada()
        self.poner(numero, 90)
        propia = self.ver(numero, self.estudiante)
        self.assertNotIn("nota", propia)
        self.assertNotIn("nota_docente", str(propia))
        lista = self.cliente.get("/entregas", headers=self.estudiante).json()
        self.assertNotIn("nota", str(lista))
        self.assertEqual(self.poner(numero, 10, self.estudiante).status_code, 403)

    def test_rechaza_valores_fuera_de_rango(self):
        numero = self.entrega_evaluada()
        for valor in (-1, 100.5, "abc"):
            self.assertEqual(self.poner(numero, valor).status_code, 422, valor)

    def test_no_se_califica_lo_que_no_tiene_resultado(self):
        numero = self.enviar()["id"]  # todavía sin evaluar
        self.assertEqual(self.poner(numero, 50).status_code, 409)

    def test_un_docente_ajeno_no_puede_calificar(self):
        numero = self.entrega_evaluada()
        self.cliente.post("/docentes", headers=self.docente, json={
            "correo": "otro@univ.edu", "nombres": "Luis", "apellidos": "Rojas",
            "clave": "clave-docente"})
        ajeno = self.acceder("otro@univ.edu", "clave-docente")
        self.assertEqual(self.poner(numero, 50, ajeno).status_code, 404)
        self.assertIsNone(self.ver(numero)["nota"]["docente"])

    def test_el_panel_resume_la_concordancia(self):
        a = self.entrega_evaluada()
        self.assertEqual(
            self.cliente.get("/panel", headers=self.docente).json()
            ["concordancia"], {"pares": 0})
        self.poner(a, 90)
        sistema = self.ver(a)["nota"]["sistema"]["total"]
        resumen = self.cliente.get("/panel", headers=self.docente).json()[
            "concordancia"]
        self.assertEqual(resumen["pares"], 1)
        self.assertEqual(resumen["diferencia_media"], round(sistema - 90, 1))
        self.assertEqual(resumen["sesgo"], round(sistema - 90, 1))
        self.assertEqual(resumen["porcentaje_dentro_de_10"], 100.0)
        self.assertIsNone(resumen["correlacion"])  # faltan pares

    def test_la_exportacion_trae_ambas_notas_y_la_version(self):
        numero = self.entrega_evaluada()
        self.poner(numero, 85)
        sistema = self.ver(numero)["nota"]["sistema"]["total"]
        texto = self.cliente.get(
            f"/exportar/entregas?curso_id={self.curso}", headers=self.docente
        ).content.decode("utf-8-sig")
        fila = next(csv.DictReader(io.StringIO(texto)))
        self.assertEqual(float(fila["nota_sistema"]), sistema)
        self.assertEqual(fila["nota_docente"], "85.0")
        self.assertEqual(fila["nota_version"], nota.VERSION)

    def test_la_nota_del_docente_se_exporta_vacia_si_no_califico(self):
        self.entrega_evaluada()
        texto = self.cliente.get(
            f"/exportar/entregas?curso_id={self.curso}", headers=self.docente
        ).content.decode("utf-8-sig")
        fila = next(csv.DictReader(io.StringIO(texto)))
        self.assertEqual(fila["nota_docente"], "")
        self.assertNotEqual(fila["nota_sistema"], "")


if __name__ == "__main__":
    unittest.main()
