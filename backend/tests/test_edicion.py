"""Corrección de errores: paralelos, códigos de inscripción y datos de estudiantes."""

import unittest

try:
    import test_api
    from api import consentimiento
    DISPONIBLE = test_api.TestClient is not None
except ImportError:
    DISPONIBLE = False


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasEdicion(unittest.TestCase):
    def setUp(self):
        test_api.PruebasApi.setUp(self)

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)
    enviar = lambda self: test_api.PruebasApi.enviar(self)
    id_estudiante = lambda self, *a, **k: test_api.PruebasApi.id_estudiante(
        self, *a, **k)

    def grupo(self, nombre="Paralelo A", tipo="experimental"):
        respuesta = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": nombre, "tipo": tipo})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()["id"]

    def ver_grupo(self, numero):
        grupos = self.cliente.get(
            f"/grupos?curso_id={self.curso}", headers=self.docente).json()
        return next(g for g in grupos if g["id"] == numero)

    def cambiar_grupo(self, numero, **datos):
        return self.cliente.patch(
            f"/grupos/{numero}", headers=self.docente, json=datos)

    def mover(self, codigo, grupo):
        self.cliente.put(
            f"/cursos/{self.curso}/estudiantes/{self.id_estudiante(codigo)}",
            headers=self.docente, json={"grupo_id": grupo}).raise_for_status()

    def registrar(self, grupo, correo="ana@correo.com"):
        codigo = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": grupo}).json()
        respuesta = self.cliente.post("/registro", json={
            "correo": correo, "clave": "clave-segura",
            "nombres": "Ana", "apellidos": "Pérez",
            "codigo_inscripcion": codigo["codigo"], "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return codigo, respuesta.json()

    # --- paralelos ---

    def test_corregir_nombre_y_tipo_de_un_paralelo_sin_entregas(self):
        numero = self.grupo("Paralelo Z", "control")
        self.assertEqual(self.cambiar_grupo(
            numero, nombre="  Paralelo B ", tipo="experimental").status_code, 204)
        grupo = self.ver_grupo(numero)
        self.assertEqual((grupo["nombre"], grupo["tipo"]),
                         ("Paralelo B", "experimental"))

    def test_nombre_repetido_solo_dentro_del_mismo_curso(self):
        self.grupo("Uno")
        otro = self.grupo("Dos")
        self.assertEqual(self.cambiar_grupo(otro, nombre="Uno").status_code, 409)
        # En otro curso puede haber un paralelo con el mismo nombre.
        otro_curso = self.cliente.post(
            "/cursos", headers=self.docente,
            json={"nombre": "Algoritmos", "gestion": "1/2027"}).json()["id"]
        repetido = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": otro_curso, "nombre": "Uno", "tipo": "control"})
        self.assertEqual(repetido.status_code, 201)

    def test_con_entregas_solo_se_corrige_el_nombre(self):
        self.assertTrue(self.ver_grupo(self.paralelo)["estudiantes"] >= 2)
        self.enviar()
        self.assertTrue(self.ver_grupo(self.paralelo)["con_entregas"])
        bloqueado = self.cambiar_grupo(self.paralelo, tipo="control")
        self.assertEqual(bloqueado.status_code, 409)
        self.assertIn("comparación", bloqueado.json()["detail"])
        self.assertEqual(self.cambiar_grupo(
            self.paralelo, nombre="Corregido").status_code, 204)
        # Repetir el mismo tipo no es un cambio.
        self.assertEqual(self.cambiar_grupo(
            self.paralelo, tipo="experimental").status_code, 204)
        self.assertEqual(self.ver_grupo(self.paralelo)["tipo"], "experimental")

    def test_conteos_del_paralelo(self):
        numero = self.grupo()
        self.mover("est-001", numero)
        self.registrar(numero)
        grupo = self.ver_grupo(numero)
        self.assertEqual((grupo["estudiantes"], grupo["codigos"]), (2, 1))
        self.assertFalse(grupo["con_entregas"])

    def test_eliminar_solo_un_paralelo_vacio(self):
        con_estudiante = self.grupo("Con estudiante")
        self.mover("est-001", con_estudiante)
        ruta = f"/grupos/{con_estudiante}"
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 409)
        self.mover("est-001", self.paralelo)
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 204)

        con_codigo = self.grupo("Con codigo")
        codigo = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": con_codigo}).json()
        ruta = f"/grupos/{con_codigo}"
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 409)
        self.cliente.delete(
            f"/inscripciones/{codigo['id']}", headers=self.docente
        ).raise_for_status()
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 204)
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 404)

    def test_el_estudiante_no_edita_paralelos(self):
        numero = self.grupo()
        for respuesta in (
            self.cliente.patch(f"/grupos/{numero}", headers=self.estudiante,
                               json={"nombre": "X"}),
            self.cliente.delete(f"/grupos/{numero}", headers=self.estudiante),
        ):
            self.assertEqual(respuesta.status_code, 403)

    # --- códigos de inscripción ---

    def test_eliminar_codigo_sin_uso_pero_no_con_registrados(self):
        numero = self.grupo()
        sin_uso = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": numero}).json()
        self.assertEqual(self.cliente.delete(
            f"/inscripciones/{sin_uso['id']}", headers=self.docente
        ).status_code, 204)
        usado, _ = self.registrar(numero)
        rechazado = self.cliente.delete(
            f"/inscripciones/{usado['id']}", headers=self.docente)
        self.assertEqual(rechazado.status_code, 409)
        self.assertEqual(self.cliente.delete(
            "/inscripciones/9999", headers=self.docente).status_code, 404)

    # --- datos de un estudiante ---

    def test_corregir_correo_y_nombres(self):
        numero = self.grupo()
        _, cuenta = self.registrar(numero, "ana@correo.con")
        usuario = self.id_estudiante(cuenta["codigo"])
        ruta = f"/estudiantes/{usuario}"
        self.assertEqual(self.cliente.patch(
            ruta, headers=self.docente,
            json={"correo": " ANA@correo.com ", "nombres": "  Ana   María ",
                  "apellidos": "Pérez Rojas", "apodo": ""}).status_code, 204)

        viejo = self.cliente.post("/acceso", json={
            "codigo": "ana@correo.con", "clave": "clave-segura"})
        self.assertEqual(viejo.status_code, 401)
        nuevo = self.cliente.post("/acceso", json={
            "codigo": "ana@correo.com", "clave": "clave-segura"})
        self.assertEqual(nuevo.status_code, 200)
        self.assertEqual(nuevo.json()["codigo"], cuenta["codigo"])
        self.assertEqual(nuevo.json()["nombre"], "Ana María Pérez Rojas")
        lista = self.cliente.get(
            f"/estudiantes?curso_id={self.curso}", headers=self.docente).json()
        fila = next(u for u in lista if u["id"] == usuario)
        self.assertEqual((fila["correo"], fila["nombres"]),
                         ("ana@correo.com", "Ana María"))

    def test_correo_invalido_repetido_o_de_cuenta_manual(self):
        numero = self.grupo()
        self.registrar(numero, "uno@correo.com")
        _, otra = self.registrar(numero, "dos@correo.com")
        ruta = f"/estudiantes/{self.id_estudiante(otra['codigo'])}"
        for correo, esperado in (("sin-arroba", 422), ("uno@correo.com", 409)):
            respuesta = self.cliente.patch(
                ruta, headers=self.docente, json={"correo": correo})
            self.assertEqual(respuesta.status_code, esperado, correo)
        manual = self.cliente.patch(
            f"/estudiantes/{self.id_estudiante('est-001')}",
            headers=self.docente, json={"correo": "nuevo@correo.com"})
        self.assertEqual(manual.status_code, 409)
        self.assertIn("manualmente", manual.json()["detail"])

    def test_codigo_repetido_dice_cual_es_el_problema(self):
        respuesta = self.cliente.patch(
            f"/estudiantes/{self.id_estudiante('est-001')}",
            headers=self.docente, json={"codigo": "est-002"})
        self.assertEqual(respuesta.status_code, 409)
        self.assertIn("código", respuesta.json()["detail"])


if __name__ == "__main__":
    unittest.main()
