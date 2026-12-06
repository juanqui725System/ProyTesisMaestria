"""Corrección de errores: grupos, códigos de inscripción y correos."""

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

    def grupo(self, nombre="Paralelo A", tipo="experimental"):
        respuesta = self.cliente.post(
            "/grupos", headers=self.docente, json={"nombre": nombre, "tipo": tipo})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()["id"]

    def ver_grupo(self, numero):
        grupos = self.cliente.get("/grupos", headers=self.docente).json()
        return next(g for g in grupos if g["id"] == numero)

    def cambiar_grupo(self, numero, **datos):
        return self.cliente.patch(
            f"/grupos/{numero}", headers=self.docente, json=datos)

    def id_de(self, codigo):
        lista = self.cliente.get("/usuarios", headers=self.docente).json()
        return next(u["id"] for u in lista if u["codigo"] == codigo)

    def mover(self, codigo, grupo):
        self.cliente.patch(
            f"/usuarios/{self.id_de(codigo)}", headers=self.docente,
            json={"grupo_id": grupo}).raise_for_status()

    def registrar(self, grupo, correo="ana@correo.com"):
        codigo = self.cliente.post(
            "/inscripciones", headers=self.docente,
            json={"grupo_id": grupo}).json()
        respuesta = self.cliente.post("/registro", json={
            "correo": correo, "clave": "clave-segura",
            "codigo_inscripcion": codigo["codigo"], "consentimiento": True,
            "version_consentimiento": consentimiento.VERSION})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return codigo, respuesta.json()

    # --- grupos ---

    def test_corregir_nombre_y_tipo_de_un_grupo_sin_entregas(self):
        numero = self.grupo("Paralelo Z", "control")
        self.assertEqual(self.cambiar_grupo(
            numero, nombre="  Paralelo B ", tipo="experimental").status_code, 204)
        grupo = self.ver_grupo(numero)
        self.assertEqual((grupo["nombre"], grupo["tipo"]),
                         ("Paralelo B", "experimental"))

    def test_nombre_repetido(self):
        self.grupo("Uno")
        otro = self.grupo("Dos")
        self.assertEqual(self.cambiar_grupo(otro, nombre="Uno").status_code, 409)

    def test_con_entregas_solo_se_corrige_el_nombre(self):
        numero = self.grupo()
        self.mover("est-001", numero)
        self.enviar()
        self.assertTrue(self.ver_grupo(numero)["con_entregas"])
        bloqueado = self.cambiar_grupo(numero, tipo="control")
        self.assertEqual(bloqueado.status_code, 409)
        self.assertIn("comparación", bloqueado.json()["detail"])
        self.assertEqual(self.cambiar_grupo(
            numero, nombre="Corregido").status_code, 204)
        # Repetir el mismo tipo no es un cambio.
        self.assertEqual(self.cambiar_grupo(
            numero, tipo="experimental").status_code, 204)
        self.assertEqual(self.ver_grupo(numero)["tipo"], "experimental")

    def test_conteos_del_grupo(self):
        numero = self.grupo()
        self.mover("est-001", numero)
        self.registrar(numero)
        grupo = self.ver_grupo(numero)
        self.assertEqual((grupo["estudiantes"], grupo["codigos"]), (2, 1))
        self.assertFalse(grupo["con_entregas"])

    def test_eliminar_solo_un_grupo_vacio(self):
        con_estudiante = self.grupo("Con estudiante")
        self.mover("est-001", con_estudiante)
        ruta = f"/grupos/{con_estudiante}"
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 409)
        self.mover("est-001", None)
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

    def test_el_estudiante_no_edita_grupos(self):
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

    # --- correo y código de un estudiante ---

    def test_corregir_el_correo(self):
        numero = self.grupo()
        _, cuenta = self.registrar(numero, "ana@correo.con")
        usuario = self.id_de(cuenta["codigo"])
        ruta = f"/usuarios/{usuario}"
        self.assertEqual(self.cliente.patch(
            ruta, headers=self.docente,
            json={"correo": " ANA@correo.com "}).status_code, 204)

        viejo = self.cliente.post("/acceso", json={
            "codigo": "ana@correo.con", "clave": "clave-segura"})
        self.assertEqual(viejo.status_code, 401)
        nuevo = self.cliente.post("/acceso", json={
            "codigo": "ana@correo.com", "clave": "clave-segura"})
        self.assertEqual(nuevo.status_code, 200)
        self.assertEqual(nuevo.json()["codigo"], cuenta["codigo"])
        lista = self.cliente.get("/usuarios", headers=self.docente).json()
        self.assertEqual(
            next(u for u in lista if u["id"] == usuario)["correo"],
            "ana@correo.com")

    def test_correo_invalido_repetido_o_de_cuenta_manual(self):
        numero = self.grupo()
        self.registrar(numero, "uno@correo.com")
        _, otra = self.registrar(numero, "dos@correo.com")
        ruta = f"/usuarios/{self.id_de(otra['codigo'])}"
        for correo, esperado in (("sin-arroba", 422), ("uno@correo.com", 409)):
            respuesta = self.cliente.patch(
                ruta, headers=self.docente, json={"correo": correo})
            self.assertEqual(respuesta.status_code, esperado, correo)
        manual = self.cliente.patch(
            f"/usuarios/{self.id_de('est-001')}", headers=self.docente,
            json={"correo": "nuevo@correo.com"})
        self.assertEqual(manual.status_code, 409)
        self.assertIn("manualmente", manual.json()["detail"])

    def test_codigo_repetido_dice_cual_es_el_problema(self):
        respuesta = self.cliente.patch(
            f"/usuarios/{self.id_de('est-001')}", headers=self.docente,
            json={"codigo": "est-002"})
        self.assertEqual(respuesta.status_code, 409)
        self.assertIn("código", respuesta.json()["detail"])


if __name__ == "__main__":
    unittest.main()
