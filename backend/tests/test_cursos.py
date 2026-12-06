"""Varios cursos y docentes: cada uno ve solo lo suyo."""

import unittest

try:
    import test_api
    from api import consentimiento
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasCursos(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)  # docente administrador con el curso 1
        self.ajeno = self.crear_docente("otro@univ.edu", "Luis", "Rojas")
        # El docente ajeno crea su propio curso, con un paralelo y una práctica.
        self.curso_b = self.cliente.post(
            "/cursos", headers=self.ajeno,
            json={"nombre": "Algoritmos", "gestion": "1/2027"}).json()["id"]
        self.paralelo_b = self.cliente.post(
            "/grupos", headers=self.ajeno,
            json={"curso_id": self.curso_b, "nombre": "B",
                  "tipo": "control"}).json()["id"]
        self.practica_b = self.cliente.post(
            "/practicas", headers=self.ajeno, json={
                "curso_id": self.curso_b, "titulo": "Ordenar",
                "enunciado": "Ordena.", "publicada": True,
                "casos": [{"nombre": "uno", "entrada": "1", "salida": "1"}],
            }).json()["id"]

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    enviar = lambda self: test_api.PruebasApi.enviar(self)
    id_estudiante = lambda self, *a, **k: test_api.PruebasApi.id_estudiante(
        self, *a, **k)

    def crear_docente(self, correo, nombres, apellidos):
        respuesta = self.cliente.post(
            "/docentes", headers=self.docente,
            json={"correo": correo, "nombres": nombres, "apellidos": apellidos,
                  "clave": "clave-docente"})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return self.acceder(correo, "clave-docente")

    def registrar_en(self, curso, grupo, correo="ana@correo.com"):
        codigo = self.cliente.post(
            "/inscripciones", headers=self.docente if curso == self.curso
            else self.ajeno, json={"grupo_id": grupo}).json()["codigo"]
        respuesta = self.cliente.post("/registro", json={
            "correo": correo, "clave": "clave-segura", "nombres": "Ana",
            "apellidos": "Pérez", "codigo_inscripcion": codigo,
            "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()

    # --- aislamiento entre docentes ---

    def test_un_docente_ajeno_no_ve_ni_toca_el_curso(self):
        entrega = self.enviar()["id"]
        numero = self.id_estudiante("est-001")
        a = self.curso
        intentos = [
            self.cliente.get(f"/grupos?curso_id={a}", headers=self.ajeno),
            self.cliente.get(f"/estudiantes?curso_id={a}", headers=self.ajeno),
            self.cliente.get(f"/inscripciones?curso_id={a}", headers=self.ajeno),
            self.cliente.get(f"/practicas/{self.practica}", headers=self.ajeno),
            self.cliente.get(f"/entregas/{entrega}", headers=self.ajeno),
            self.cliente.post(f"/entregas/{entrega}/reevaluar", headers=self.ajeno),
            self.cliente.post(f"/entregas/{entrega}/retroalimentacion",
                              headers=self.ajeno),
            self.cliente.put(f"/practicas/{self.practica}", headers=self.ajeno,
                             json={"curso_id": a, "titulo": "X", "enunciado": "x",
                                   "casos": [{"nombre": "c", "entrada": "",
                                              "salida": ""}]}),
            self.cliente.delete(f"/practicas/{self.practica}", headers=self.ajeno),
            self.cliente.post("/practicas", headers=self.ajeno, json={
                "curso_id": a, "titulo": "Intruso", "enunciado": "x",
                "casos": [{"nombre": "c", "entrada": "", "salida": ""}]}),
            self.cliente.post("/grupos", headers=self.ajeno,
                              json={"curso_id": a, "nombre": "Z",
                                    "tipo": "control"}),
            self.cliente.patch(f"/grupos/{self.paralelo}", headers=self.ajeno,
                               json={"nombre": "Z"}),
            self.cliente.delete(f"/grupos/{self.paralelo}", headers=self.ajeno),
            self.cliente.post("/inscripciones", headers=self.ajeno,
                              json={"grupo_id": self.paralelo}),
            self.cliente.patch(f"/estudiantes/{numero}", headers=self.ajeno,
                               json={"clave": "otra-clave-larga"}),
            self.cliente.put(f"/cursos/{a}/estudiantes/{numero}",
                             headers=self.ajeno, json={"activa": False}),
            self.cliente.patch(f"/cursos/{a}", headers=self.ajeno,
                               json={"activo": False}),
        ]
        self.assertEqual({r.status_code for r in intentos}, {404},
                         [r.status_code for r in intentos])

    def test_las_listas_solo_incluyen_lo_propio(self):
        self.enviar()
        mios = self.cliente.get("/practicas", headers=self.ajeno).json()
        self.assertEqual([p["id"] for p in mios], [self.practica_b])
        self.assertEqual(
            self.cliente.get("/entregas", headers=self.ajeno).json(), [])
        panel = self.cliente.get("/panel", headers=self.ajeno).json()
        self.assertEqual(panel["entregas"], 0)
        # Pedir el curso ajeno por parámetro tampoco amplía lo que ve.
        panel = self.cliente.get(
            f"/panel?curso_id={self.curso}", headers=self.ajeno).json()
        self.assertEqual(panel["entregas"], 0)
        ver = self.cliente.get(
            f"/entregas?curso_id={self.curso}", headers=self.ajeno).json()
        self.assertEqual(ver, [])

    def test_el_administrador_ve_todos_los_cursos(self):
        propios = {c["id"] for c in self.cliente.get(
            "/cursos", headers=self.ajeno).json()}
        todos = {c["id"] for c in self.cliente.get(
            "/cursos", headers=self.docente).json()}
        self.assertEqual(propios, {self.curso_b})
        self.assertEqual(todos, {self.curso, self.curso_b})
        self.assertEqual(self.cliente.get(
            f"/estudiantes?curso_id={self.curso_b}",
            headers=self.docente).status_code, 200)

    # --- docentes de un curso ---

    def test_agregar_y_quitar_docentes_de_un_curso(self):
        ruta = f"/cursos/{self.curso_b}/docentes"
        self.assertEqual(self.cliente.post(
            ruta, headers=self.ajeno,
            json={"usuario": "nadie@univ.edu"}).status_code, 404)
        # Se agrega por correo o por código, y no se repite.
        otro = self.cliente.get("/docentes", headers=self.docente).json()
        codigo = next(d["codigo"] for d in otro if d["correo"] == "otro@univ.edu")
        self.assertEqual(self.cliente.post(
            ruta, headers=self.ajeno, json={"usuario": codigo}).status_code, 409)
        nuevo = self.crear_docente("tercero@univ.edu", "Eva", "Soto")
        self.assertEqual(self.cliente.get(
            f"/practicas/{self.practica}", headers=nuevo).status_code, 404)
        self.assertEqual(self.cliente.post(
            f"/cursos/{self.curso}/docentes", headers=self.docente,
            json={"usuario": " Tercero@univ.edu "}).status_code, 204)
        self.assertEqual(self.cliente.get(
            f"/practicas/{self.practica}", headers=nuevo).status_code, 200)
        # Ya no ve el curso cuando lo quitan, pero el último docente no se quita.
        miembros = self.cliente.get("/cursos", headers=nuevo).json()[0]["docentes"]
        id_nuevo = next(d["id"] for d in miembros if d["correo"] == "tercero@univ.edu")
        self.assertEqual(self.cliente.delete(
            f"/cursos/{self.curso}/docentes/{id_nuevo}",
            headers=self.docente).status_code, 204)
        self.assertEqual(self.cliente.get(
            f"/practicas/{self.practica}", headers=nuevo).status_code, 404)
        otro = next(d["id"] for d in self.cliente.get(
            f"/cursos", headers=self.ajeno).json()[0]["docentes"])
        ultimo = self.cliente.delete(
            f"/cursos/{self.curso_b}/docentes/{otro}", headers=self.ajeno)
        self.assertEqual(ultimo.status_code, 409)

    def test_no_se_agrega_a_un_estudiante_como_docente(self):
        respuesta = self.cliente.post(
            f"/cursos/{self.curso}/docentes", headers=self.docente,
            json={"usuario": "est-001"})
        self.assertEqual(respuesta.status_code, 404)

    def test_crear_curso_repetido_y_archivar(self):
        repetido = self.cliente.post(
            "/cursos", headers=self.ajeno,
            json={"nombre": "  Algoritmos ", "gestion": "1/2027"})
        self.assertEqual(repetido.status_code, 409)
        otra_gestion = self.cliente.post(
            "/cursos", headers=self.ajeno,
            json={"nombre": "Algoritmos", "gestion": "2/2027"})
        self.assertEqual(otra_gestion.status_code, 201)
        self.assertEqual(self.cliente.post(
            "/cursos", headers=self.ajeno,
            json={"nombre": "   ", "gestion": "1/2027"}).status_code, 422)

    # --- administración de docentes ---

    def test_solo_el_administrador_gestiona_docentes(self):
        for respuesta in (
            self.cliente.get("/docentes", headers=self.ajeno),
            self.cliente.post("/docentes", headers=self.ajeno, json={
                "correo": "x@y.com", "nombres": "X", "apellidos": "Y",
                "clave": "clave-docente"}),
            self.cliente.patch("/docentes/1", headers=self.ajeno,
                               json={"activo": False}),
            self.cliente.get("/docentes", headers=self.estudiante),
        ):
            self.assertEqual(respuesta.status_code, 403)

    def test_cuenta_de_docente(self):
        lista = self.cliente.get("/docentes", headers=self.docente).json()
        nuevo = next(d for d in lista if d["correo"] == "otro@univ.edu")
        self.assertRegex(nuevo["codigo"], r"^doc-\d{3}$")
        self.assertEqual(nuevo["nombre"], "Luis Rojas")
        self.assertFalse(nuevo["administrador"])
        repetido = self.cliente.post("/docentes", headers=self.docente, json={
            "correo": "OTRO@univ.edu", "nombres": "Luis", "apellidos": "Rojas",
            "clave": "clave-docente"})
        self.assertEqual(repetido.status_code, 409)
        ingreso = self.cliente.post("/acceso", json={
            "codigo": "otro@univ.edu", "clave": "clave-docente"}).json()
        self.assertEqual(ingreso["rol"], "docente")
        self.assertFalse(ingreso["administrador"])

    def test_bloquear_y_restablecer_la_clave_de_un_docente(self):
        lista = self.cliente.get("/docentes", headers=self.docente).json()
        numero = next(d["id"] for d in lista if d["correo"] == "otro@univ.edu")
        self.cliente.patch(f"/docentes/{numero}", headers=self.docente,
                           json={"activo": False}).raise_for_status()
        self.assertEqual(self.cliente.get(
            "/cursos", headers=self.ajeno).status_code, 401)
        self.cliente.patch(f"/docentes/{numero}", headers=self.docente,
                           json={"activo": True, "clave": "clave-nueva-1"}
                           ).raise_for_status()
        self.assertEqual(self.cliente.post("/acceso", json={
            "codigo": "otro@univ.edu", "clave": "clave-nueva-1"}).status_code, 200)

    def test_el_administrador_no_se_quita_permisos_ni_se_bloquea(self):
        lista = self.cliente.get("/docentes", headers=self.docente).json()
        propio = next(d["id"] for d in lista if d["codigo"] == "docente")
        for cambio in ({"administrador": False}, {"activo": False}):
            respuesta = self.cliente.patch(
                f"/docentes/{propio}", headers=self.docente, json=cambio)
            self.assertEqual(respuesta.status_code, 409, cambio)

    # --- estudiantes en varios cursos ---

    def test_un_estudiante_se_une_a_otro_curso(self):
        cuenta = self.registrar_en(self.curso, self.paralelo)
        cabecera = {"Authorization": f"Bearer {cuenta['ficha']}"}
        antes = self.cliente.get("/practicas", headers=cabecera).json()
        self.assertEqual([p["id"] for p in antes], [self.practica])

        codigo = self.cliente.post(
            "/inscripciones", headers=self.ajeno,
            json={"grupo_id": self.paralelo_b}).json()["codigo"]
        unido = self.cliente.post(
            "/unirse", headers=cabecera, json={"codigo_inscripcion": codigo})
        self.assertEqual(unido.status_code, 201, unido.text)
        self.assertEqual(unido.json()["curso"], "Algoritmos")
        despues = self.cliente.get("/practicas", headers=cabecera).json()
        self.assertEqual({p["id"] for p in despues},
                         {self.practica, self.practica_b})
        self.assertEqual({p["curso"] for p in despues},
                         {"Programación I", "Algoritmos"})
        # No se repite, y cada docente ve al estudiante solo en su curso.
        repetido = self.cliente.post(
            "/unirse", headers=cabecera, json={"codigo_inscripcion": codigo})
        self.assertEqual(repetido.status_code, 409)
        en_b = self.cliente.get(
            f"/estudiantes?curso_id={self.curso_b}", headers=self.ajeno).json()
        self.assertEqual([e["correo"] for e in en_b], ["ana@correo.com"])
        lista = self.cliente.get(
            f"/inscripciones?curso_id={self.curso_b}", headers=self.ajeno).json()
        self.assertEqual(lista[0]["registrados"], 1)

    def test_correo_existente_se_une_en_vez_de_registrarse(self):
        self.registrar_en(self.curso, self.paralelo)
        codigo = self.cliente.post(
            "/inscripciones", headers=self.ajeno,
            json={"grupo_id": self.paralelo_b}).json()["codigo"]
        repetido = self.cliente.post("/registro", json={
            "correo": "ana@correo.com", "clave": "clave-segura",
            "nombres": "Ana", "apellidos": "Pérez", "codigo_inscripcion": codigo,
            "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION})
        self.assertEqual(repetido.status_code, 409)

    def test_solo_los_estudiantes_se_unen_y_el_retirado_no_vuelve_solo(self):
        codigo = self.cliente.post(
            "/inscripciones", headers=self.ajeno,
            json={"grupo_id": self.paralelo_b}).json()["codigo"]
        self.assertEqual(self.cliente.post(
            "/unirse", headers=self.docente,
            json={"codigo_inscripcion": codigo}).status_code, 403)
        cuenta = self.registrar_en(self.curso, self.paralelo)
        cabecera = {"Authorization": f"Bearer {cuenta['ficha']}"}
        self.cliente.post("/unirse", headers=cabecera,
                          json={"codigo_inscripcion": codigo}).raise_for_status()
        numero = self.id_estudiante(cuenta["codigo"], self.ajeno, self.curso_b)
        self.cliente.put(f"/cursos/{self.curso_b}/estudiantes/{numero}",
                         headers=self.ajeno, json={"activa": False}
                         ).raise_for_status()
        retirado = self.cliente.post(
            "/unirse", headers=cabecera, json={"codigo_inscripcion": codigo})
        self.assertEqual(retirado.status_code, 409)
        self.assertIn("retiró", retirado.json()["detail"])

    def test_el_estudiante_no_ve_practicas_de_cursos_ajenos(self):
        ruta = f"/practicas/{self.practica_b}"
        self.assertEqual(
            self.cliente.get(ruta, headers=self.estudiante).status_code, 404)
        envio = self.cliente.post(
            "/entregas", headers=self.estudiante,
            json={"practica_id": self.practica_b, "codigo": "int main(){}"})
        self.assertEqual(envio.status_code, 404)

    def test_curso_archivado_desaparece_para_el_estudiante(self):
        self.cliente.patch(f"/cursos/{self.curso}", headers=self.docente,
                           json={"activo": False}).raise_for_status()
        self.assertEqual(
            self.cliente.get("/practicas", headers=self.estudiante).json(), [])
        panel = self.cliente.get("/mi-panel", headers=self.estudiante).json()
        self.assertEqual(panel["publicadas"], 0)
        # El docente conserva el acceso a sus datos.
        self.assertEqual(self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).status_code, 200)

    # --- nombres reales ---

    def test_los_nombres_solo_se_ven_si_el_curso_lo_permite(self):
        cuenta = self.registrar_en(self.curso, self.paralelo)
        cabecera = {"Authorization": f"Bearer {cuenta['ficha']}"}
        self.cliente.post(
            "/entregas", headers=cabecera,
            json={"practica_id": self.practica, "codigo": "int main(){}"})

        def primera():
            return self.cliente.get("/entregas", headers=self.docente).json()[0]

        self.assertIsNone(primera()["nombre"])
        self.cliente.patch(f"/cursos/{self.curso}", headers=self.docente,
                           json={"mostrar_nombres": True}).raise_for_status()
        self.assertEqual(primera()["nombre"], "Ana Pérez")
        detalle = self.cliente.get(
            f"/entregas/{primera()['id']}", headers=self.docente).json()
        self.assertEqual(detalle["nombre"], "Ana Pérez")
        # El estudiante nunca recibe nombres de otros.
        propia = self.cliente.get("/entregas", headers=cabecera).json()[0]
        self.assertNotIn("nombre", propia)

    def test_misma_persona_distinta_condicion_segun_el_curso(self):
        """Es de control en un curso y experimental en el otro."""
        cuenta = self.registrar_en(self.curso, self.paralelo)  # experimental
        cabecera = {"Authorization": f"Bearer {cuenta['ficha']}"}
        codigo = self.cliente.post(
            "/inscripciones", headers=self.ajeno,
            json={"grupo_id": self.paralelo_b}).json()["codigo"]  # control
        self.cliente.post("/unirse", headers=cabecera,
                          json={"codigo_inscripcion": codigo}).raise_for_status()
        from api import retro
        from api.modelos import Entrega, Evaluacion

        def corresponde(practica):
            with self.Sesion() as bd:
                entrega = Entrega(
                    usuario_id=self.id_estudiante(cuenta["codigo"]),
                    practica_id=practica, lenguaje="cpp", codigo="x",
                    intento=1, estado="evaluada")
                bd.add(entrega)
                bd.flush()
                evaluacion = Evaluacion(
                    entrega_id=entrega.id, estado="evaluada",
                    iniciada=entrega.enviada)
                return retro.corresponde(bd, entrega, evaluacion)

        self.assertTrue(corresponde(self.practica))
        self.assertFalse(corresponde(self.practica_b))


if __name__ == "__main__":
    unittest.main()
