"""Fecha límite de entrega de las prácticas."""

import unittest
from datetime import datetime, timedelta, timezone

try:
    import test_api
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


def iso(dias):
    return (datetime.now(timezone.utc) + timedelta(days=dias)).isoformat()


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasFechaLimite(unittest.TestCase):
    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)

    def setUp(self):
        test_api.PruebasApi.setUp(self)

    def poner(self, limite):
        actual = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).json()
        cuerpo = {k: actual[k] for k in (
            "curso_id", "titulo", "enunciado", "formato_entrada",
            "formato_salida", "lenguaje", "limite_segundos",
            "limite_memoria_mb", "publicada", "casos")}
        cuerpo["fecha_limite"] = limite
        return self.cliente.put(
            f"/practicas/{self.practica}", headers=self.docente, json=cuerpo)

    def enviar(self):
        return self.cliente.post("/entregas", headers=self.estudiante, json={
            "practica_id": self.practica, "codigo": "int main() {}"})

    def test_sin_plazo_se_puede_enviar(self):
        self.assertEqual(self.enviar().status_code, 202)

    def test_plazo_futuro_permite_enviar_y_se_muestra(self):
        self.assertEqual(self.poner(iso(2)).status_code, 204)
        p = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.estudiante).json()
        self.assertIsNotNone(p["fecha_limite"])
        self.assertFalse(p["cerrada"])
        self.assertEqual(self.enviar().status_code, 202)

    def test_plazo_vencido_rechaza_la_entrega(self):
        self.assertEqual(self.poner(iso(-1)).status_code, 204)
        p = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.estudiante).json()
        self.assertTrue(p["cerrada"])
        r = self.enviar()
        self.assertEqual(r.status_code, 403)
        self.assertIn("plazo", r.json()["detail"])

    def test_el_docente_puede_cambiar_el_plazo_con_entregas(self):
        self.assertEqual(self.enviar().status_code, 202)
        self.assertEqual(self.poner(iso(-1)).status_code, 204)
        self.assertEqual(self.poner(None).status_code, 204)
        self.assertEqual(self.enviar().status_code, 202)

    def test_el_listado_trae_el_plazo(self):
        self.poner(iso(3))
        lista = self.cliente.get("/practicas", headers=self.estudiante).json()
        self.assertIsNotNone(lista[0]["fecha_limite"])
        self.assertFalse(lista[0]["cerrada"])

    def test_grupo_de_ejercicios_y_resuelta(self):
        actual = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).json()
        cuerpo = {k: actual[k] for k in (
            "curso_id", "titulo", "enunciado", "formato_entrada",
            "formato_salida", "lenguaje", "limite_segundos",
            "limite_memoria_mb", "publicada", "casos")}
        cuerpo["grupo"] = "  Práctica   1 "
        self.assertEqual(self.cliente.put(
            f"/practicas/{self.practica}", headers=self.docente,
            json=cuerpo).status_code, 204)
        lista = self.cliente.get("/practicas", headers=self.estudiante).json()
        self.assertEqual(lista[0]["grupo"], "Práctica 1")
        self.assertFalse(lista[0]["resuelta"])

    def nueva(self, titulo, grupo, limite=None):
        actual = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).json()
        cuerpo = {k: actual[k] for k in (
            "curso_id", "enunciado", "formato_entrada", "formato_salida",
            "lenguaje", "limite_segundos", "limite_memoria_mb", "publicada",
            "casos")}
        cuerpo.update(titulo=titulo, grupo=grupo, fecha_limite=limite)
        return self.cliente.post(
            "/practicas", headers=self.docente, json=cuerpo).json()["id"]

    def plazo_de(self, id_):
        return self.cliente.get(
            f"/practicas/{id_}", headers=self.docente).json()["fecha_limite"]

    def test_el_plazo_se_comparte_en_el_grupo(self):
        a = self.nueva("Ej 1", "Práctica 1", iso(2))
        b = self.nueva("Ej 2", "Práctica 1")           # hereda
        otra = self.nueva("Suelta", "")                # sin grupo
        self.assertIsNotNone(self.plazo_de(b))
        self.assertIsNone(self.plazo_de(otra))
        # Cambiar la fecha de uno la cambia en todo el grupo.
        practica = self.cliente.get(
            f"/practicas/{a}", headers=self.docente).json()
        cuerpo = {k: practica[k] for k in (
            "curso_id", "titulo", "grupo", "enunciado", "formato_entrada",
            "formato_salida", "lenguaje", "limite_segundos",
            "limite_memoria_mb", "publicada", "casos")}
        cuerpo["fecha_limite"] = iso(10)
        self.assertEqual(self.cliente.put(
            f"/practicas/{a}", headers=self.docente, json=cuerpo).status_code, 204)
        self.assertEqual(self.plazo_de(a)[:10], self.plazo_de(b)[:10])
        self.assertIsNone(self.plazo_de(otra))
        # Quitar la fecha también se aplica a todos.
        cuerpo["fecha_limite"] = None
        self.cliente.put(f"/practicas/{a}", headers=self.docente, json=cuerpo)
        self.assertIsNone(self.plazo_de(b))


if __name__ == "__main__":
    unittest.main()
