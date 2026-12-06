"""Registro con código de inscripción, ingreso con correo y retiro de estudiantes."""

import unittest
from datetime import date, timedelta

try:
    import test_api
    from api import consentimiento, limitador
    from api.modelos import Identidad, Matricula, Usuario
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasRegistro(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)
        self.grupo = self.paralelo
        self.inscripcion = self.crear_codigo()

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    id_estudiante = lambda self, *a, **k: test_api.PruebasApi.id_estudiante(
        self, *a, **k)

    def crear_codigo(self, **datos):
        respuesta = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": self.grupo, **datos})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()

    def registrar(self, correo="Ana@Correo.com", codigo=None, **cambios):
        datos = {
            "correo": correo, "clave": "clave-segura",
            "nombres": "Ana  María", "apellidos": "Pérez Rojas", "apodo": "Anita",
            "codigo_inscripcion": codigo or self.inscripcion["codigo"],
            "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION,
        }
        datos.update(cambios)
        return self.cliente.post("/registro", json=datos)

    def test_registro_correcto(self):
        respuesta = self.registrar()
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        datos = respuesta.json()
        self.assertEqual(datos["rol"], "estudiante")
        self.assertEqual(datos["correo"], "ana@correo.com")
        self.assertEqual(datos["nombre"], "Ana María Pérez Rojas")
        self.assertEqual(datos["apodo"], "Anita")
        self.assertFalse(datos["administrador"])
        self.assertRegex(datos["codigo"], r"^est-\d{3}$")
        # La ficha devuelta ya sirve, y queda inscrito en el paralelo del código.
        cabecera = {"Authorization": f"Bearer {datos['ficha']}"}
        practicas = self.cliente.get("/practicas", headers=cabecera).json()
        self.assertEqual([p["id"] for p in practicas], [self.practica])
        lista = self.cliente.get(
            f"/estudiantes?curso_id={self.curso}", headers=self.docente).json()
        nuevo = next(u for u in lista if u["codigo"] == datos["codigo"])
        self.assertEqual(nuevo["grupo_id"], self.grupo)
        self.assertEqual(nuevo["correo"], "ana@correo.com")
        self.assertEqual(nuevo["apellidos"], "Pérez Rojas")
        with self.Sesion() as bd:
            identidad = bd.query(Identidad).one()
            self.assertEqual(
                identidad.consentimiento_version, consentimiento.VERSION)

    def test_apodo_opcional_y_nombre_obligatorio(self):
        sin_apodo = self.registrar(apodo="")
        self.assertEqual(sin_apodo.status_code, 201)
        self.assertIsNone(sin_apodo.json()["apodo"])
        for campo in ("nombres", "apellidos"):
            self.assertEqual(
                self.registrar("otro@correo.com", **{campo: "  "}).status_code,
                422, campo)

    def test_codigos_anonimos_consecutivos_y_distintos(self):
        primero = self.registrar("uno@correo.com").json()["codigo"]
        segundo = self.registrar("dos@correo.com").json()["codigo"]
        self.assertNotEqual(primero, segundo)
        self.assertGreater(segundo, primero)

    def test_ingreso_con_correo_o_con_codigo(self):
        codigo = self.registrar().json()["codigo"]
        for entrada in ("ana@correo.com", "  ANA@correo.COM ", codigo):
            respuesta = self.cliente.post(
                "/acceso", json={"codigo": entrada, "clave": "clave-segura"})
            self.assertEqual(respuesta.status_code, 200, entrada)

    def test_correo_repetido_indica_como_unirse(self):
        self.registrar()
        repetido = self.registrar("ANA@correo.com")
        self.assertEqual(repetido.status_code, 409)
        self.assertIn("Unirme a otro curso", repetido.json()["detail"])

    def test_correo_invalido_y_clave_corta(self):
        for correo in ("sin-arroba", "a@b", "a b@c.com", ""):
            self.assertEqual(
                self.registrar(correo).status_code, 422, correo)
        self.assertEqual(self.registrar(clave="corta").status_code, 422)

    def test_consentimiento_obligatorio_y_vigente(self):
        self.assertEqual(
            self.registrar(consentimiento=False).status_code, 422)
        self.assertEqual(
            self.registrar(version_consentimiento="antigua").status_code, 422)
        with self.Sesion() as bd:
            self.assertEqual(bd.query(Usuario).filter(
                Usuario.rol == "estudiante").count(), 2)  # solo los de la prueba

    def test_codigo_de_inscripcion_incorrecto(self):
        respuesta = self.registrar(codigo="XXXX-XXXX")
        self.assertEqual(respuesta.status_code, 422)
        # El mensaje no revela si el correo existe.
        self.registrar()
        otra_vez = self.registrar(codigo="XXXX-XXXX")
        self.assertEqual(otra_vez.status_code, 422)

    def test_el_codigo_no_distingue_mayusculas(self):
        minusculas = self.inscripcion["codigo"].lower()
        self.assertEqual(self.registrar(codigo=minusculas).status_code, 201)

    def test_codigo_desactivado_y_reactivado(self):
        ruta = f"/inscripciones/{self.inscripcion['id']}"
        self.cliente.patch(ruta, headers=self.docente,
                           json={"activo": False}).raise_for_status()
        self.assertEqual(self.registrar().status_code, 422)
        self.cliente.patch(ruta, headers=self.docente,
                           json={"activo": True}).raise_for_status()
        self.assertEqual(self.registrar().status_code, 201)

    def test_curso_archivado_no_admite_inscripciones(self):
        self.cliente.patch(f"/cursos/{self.curso}", headers=self.docente,
                           json={"activo": False}).raise_for_status()
        self.assertEqual(self.registrar().status_code, 422)

    def test_codigo_vencido(self):
        ayer = date.today() - timedelta(days=2)
        rechazado = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": self.grupo, "vence": ayer.isoformat()})
        self.assertEqual(rechazado.status_code, 422)
        manana = date.today() + timedelta(days=2)
        con_fecha = self.crear_codigo(vence=manana.isoformat())
        self.assertEqual(con_fecha["vence"], manana.isoformat())
        self.assertTrue(con_fecha["vigente"])

    def test_registrados_por_codigo(self):
        self.registrar("uno@correo.com")
        self.registrar("dos@correo.com")
        lista = self.cliente.get(
            f"/inscripciones?curso_id={self.curso}", headers=self.docente).json()
        propia = next(i for i in lista if i["id"] == self.inscripcion["id"])
        self.assertEqual(propia["registrados"], 2)

    def test_estudiante_retirado_no_ve_ni_entrega_las_practicas(self):
        datos = self.registrar().json()
        cabecera = {"Authorization": f"Bearer {datos['ficha']}"}
        numero = self.id_estudiante(datos["codigo"])
        ruta = f"/cursos/{self.curso}/estudiantes/{numero}"
        self.cliente.put(ruta, headers=self.docente,
                         json={"activa": False}).raise_for_status()
        # Puede ingresar, pero el curso desaparece para él.
        self.assertEqual(
            self.cliente.get("/practicas", headers=cabecera).json(), [])
        envio = self.cliente.post(
            "/entregas", headers=cabecera,
            json={"practica_id": self.practica, "codigo": "int main(){}"})
        self.assertEqual(envio.status_code, 404)
        self.cliente.put(ruta, headers=self.docente,
                         json={"activa": True}).raise_for_status()
        self.assertEqual(
            len(self.cliente.get("/practicas", headers=cabecera).json()), 1)

    def test_solo_el_docente_gestiona_codigos(self):
        for respuesta in (
            self.cliente.get(f"/inscripciones?curso_id={self.curso}",
                             headers=self.estudiante),
            self.cliente.post("/inscripciones", headers=self.estudiante,
                              json={"grupo_id": self.grupo}),
            self.cliente.patch(f"/inscripciones/{self.inscripcion['id']}",
                               headers=self.estudiante, json={"activo": False}),
            self.cliente.get(f"/inscripciones?curso_id={self.curso}"),
        ):
            self.assertIn(respuesta.status_code, (401, 403))

    def test_el_correo_no_aparece_en_los_datos_de_investigacion(self):
        self.registrar()
        panel = self.cliente.get("/panel", headers=self.docente).text
        entregas = self.cliente.get("/entregas", headers=self.docente).text
        for texto in ("ana@correo.com", "Pérez", "Anita"):
            self.assertNotIn(texto, panel + entregas)

    def test_intentos_fallidos_de_ingreso_bloquean_la_cuenta(self):
        self.registrar()
        for _ in range(5):
            respuesta = self.cliente.post(
                "/acceso", json={"codigo": "ana@correo.com", "clave": "mala"})
            self.assertEqual(respuesta.status_code, 401)
        bloqueado = self.cliente.post(
            "/acceso", json={"codigo": "ana@correo.com", "clave": "clave-segura"})
        self.assertEqual(bloqueado.status_code, 429)
        # Otra cuenta no se ve afectada.
        otra = self.cliente.post(
            "/acceso", json={"codigo": "est-001", "clave": "clave-segura"})
        self.assertEqual(otra.status_code, 200)

    def test_ingreso_correcto_reinicia_el_conteo(self):
        self.registrar()
        for _ in range(4):
            self.cliente.post(
                "/acceso", json={"codigo": "ana@correo.com", "clave": "mala"})
        self.cliente.post(
            "/acceso", json={"codigo": "ana@correo.com", "clave": "clave-segura"})
        for _ in range(4):
            respuesta = self.cliente.post(
                "/acceso", json={"codigo": "ana@correo.com", "clave": "mala"})
            self.assertEqual(respuesta.status_code, 401)

    def test_codigos_de_inscripcion_adivinados_se_limitan(self):
        for _ in range(20):
            self.assertEqual(
                self.registrar(codigo="AAAA-AAAA").status_code, 422)
        self.assertEqual(self.registrar().status_code, 429)

    def test_texto_de_consentimiento_publico(self):
        datos = self.cliente.get("/consentimiento").json()
        self.assertEqual(datos["version"], consentimiento.VERSION)
        self.assertIn("voluntaria", datos["texto"])
        self.assertIn("nombre y apellidos", datos["texto"])


if __name__ == "__main__":
    unittest.main()
