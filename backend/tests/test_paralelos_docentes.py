"""Un docente puede dictar solo algunos paralelos de un curso."""

import unittest

try:
    import test_api
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasParalelosDocentes(unittest.TestCase):
    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    id_estudiante = lambda self, *a, **k: test_api.PruebasApi.id_estudiante(
        self, *a, **k)

    def setUp(self):
        test_api.PruebasApi.setUp(self)  # administrador, curso, paralelo A, est-001
        # Un segundo paralelo con su estudiante, que ya envió una entrega.
        self.paralelo_b = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": "B", "tipo": "control"}
        ).json()["id"]
        self.cliente.post("/estudiantes", headers=self.docente, json={
            "codigo": "est-b1", "clave": "clave-estudiante",
            "grupo_id": self.paralelo_b})
        self.entrega_b = self.cliente.post(
            "/entregas", headers=self.acceder("est-b1", "clave-estudiante"),
            json={"practica_id": self.practica, "codigo": "int main() {}"}
        ).json()["id"]
        self.entrega_a = self.cliente.post(
            "/entregas", headers=self.estudiante,
            json={"practica_id": self.practica, "codigo": "int main() {}"}
        ).json()["id"]
        # Un docente nuevo, aún sin paralelos asignados.
        self.cliente.post("/docentes", headers=self.docente, json={
            "correo": "luis@univ.edu", "nombres": "Luis", "apellidos": "Rojas",
            "clave": "clave-docente"})
        self.luis = self.acceder("luis@univ.edu", "clave-docente")

    def agregar(self, grupos):
        return self.cliente.post(
            f"/cursos/{self.curso}/docentes", headers=self.docente,
            json={"usuario": "luis@univ.edu", "grupos": grupos})

    def codigos(self, ruta):
        return {e["codigo"] for e in
                self.cliente.get(ruta, headers=self.luis).json()}

    def test_sin_elegir_paralelos_dicta_todos(self):
        self.assertEqual(self.agregar(None).status_code, 204)
        lista = self.cliente.get(
            f"/grupos?curso_id={self.curso}", headers=self.luis).json()
        self.assertEqual(len(lista), 2)
        self.assertEqual(
            len(self.cliente.get("/entregas", headers=self.luis).json()), 2)

    def test_con_un_paralelo_solo_ve_ese(self):
        self.assertEqual(self.agregar([self.paralelo_b]).status_code, 204)
        grupos = self.cliente.get(
            f"/grupos?curso_id={self.curso}", headers=self.luis).json()
        self.assertEqual([g["id"] for g in grupos], [self.paralelo_b])
        self.assertEqual(
            self.codigos(f"/estudiantes?curso_id={self.curso}"), {"est-b1"})
        entregas = self.cliente.get("/entregas", headers=self.luis).json()
        self.assertEqual([e["id"] for e in entregas], [self.entrega_b])
        panel = self.cliente.get("/panel", headers=self.luis).json()
        self.assertEqual(panel["entregas"], 1)

    def test_no_alcanza_lo_de_otro_paralelo(self):
        self.agregar([self.paralelo_b])
        numero_a = self.id_estudiante("est-001")
        pruebas = [
            self.cliente.get(f"/entregas/{self.entrega_a}", headers=self.luis),
            self.cliente.post(f"/entregas/{self.entrega_a}/reevaluar",
                              headers=self.luis),
            self.cliente.patch(f"/grupos/{self.paralelo}", headers=self.luis,
                               json={"nombre": "Z"}),
            self.cliente.post("/inscripciones", headers=self.luis,
                              json={"grupo_id": self.paralelo}),
            self.cliente.patch(f"/estudiantes/{numero_a}", headers=self.luis,
                               json={"clave": "otra-clave-larga"}),
            self.cliente.put(f"/cursos/{self.curso}/estudiantes/{numero_a}",
                             headers=self.luis, json={"activa": False}),
        ]
        self.assertEqual({r.status_code for r in pruebas}, {404},
                         [r.status_code for r in pruebas])
        propia = self.cliente.get(
            f"/entregas/{self.entrega_b}", headers=self.luis)
        self.assertEqual(propia.status_code, 200)

    def test_solo_quien_dicta_todo_asigna_o_crea_paralelos(self):
        self.agregar([self.paralelo_b])
        crear = self.cliente.post(
            "/grupos", headers=self.luis,
            json={"curso_id": self.curso, "nombre": "C", "tipo": "control"})
        asignar = self.cliente.put(
            f"/cursos/{self.curso}/docentes/1", headers=self.luis,
            json={"grupos": [self.paralelo_b]})
        self.assertEqual((crear.status_code, asignar.status_code), (403, 403))

    def test_se_puede_cambiar_los_paralelos_de_un_docente(self):
        self.agregar([self.paralelo_b])
        luis = next(d for d in self.cliente.get(
            "/cursos", headers=self.docente).json()[0]["docentes"]
            if d["correo"] == "luis@univ.edu")
        self.assertEqual(luis["grupos"], [self.paralelo_b])
        r = self.cliente.put(
            f"/cursos/{self.curso}/docentes/{luis['id']}",
            headers=self.docente, json={"grupos": [self.paralelo]})
        self.assertEqual(r.status_code, 204)
        self.assertEqual(
            self.codigos(f"/estudiantes?curso_id={self.curso}"), {"est-001",
                                                                   "est-002"})
        r = self.cliente.put(
            f"/cursos/{self.curso}/docentes/{luis['id']}",
            headers=self.docente, json={"grupos": None})
        self.assertEqual(r.status_code, 204)
        self.assertEqual(len(self.codigos(f"/estudiantes?curso_id={self.curso}")), 3)

    def test_paralelos_invalidos_se_rechazan(self):
        self.assertEqual(self.agregar([]).status_code, 422)
        self.assertEqual(self.agregar([9999]).status_code, 422)
        # La falla no deja al docente a medias dentro del curso.
        self.assertEqual(self.agregar([self.paralelo_b]).status_code, 204)

    def test_quitar_a_un_docente_libera_sus_paralelos(self):
        self.agregar([self.paralelo_b])
        luis = next(d for d in self.cliente.get(
            "/cursos", headers=self.docente).json()[0]["docentes"]
            if d["correo"] == "luis@univ.edu")
        r = self.cliente.delete(
            f"/cursos/{self.curso}/docentes/{luis['id']}", headers=self.docente)
        self.assertEqual(r.status_code, 204)
        self.assertEqual(self.agregar([self.paralelo_b]).status_code, 204)


if __name__ == "__main__":
    unittest.main()
