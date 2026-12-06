"""Pruebas de la API y del trabajador con una base SQLite temporal, sin Docker."""

import unittest
from unittest.mock import patch

try:
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    from api import analisis_estatico, limitador, trabajador
    from api.base_datos import Base, obtener_bd
    from api.modelos import Usuario
    from api.principal import app
    from api.seguridad import proteger_clave
    from evaluador.contenedor import ErrorDelSistema
except ImportError:
    TestClient = None


INFORME_ANALISIS = {
    "herramientas": "prueba", "segundos": 0.5, "total_alertas": 1,
    "lineas_codigo": 10, "total_funciones": 1, "complejidad_maxima": 3,
    "complejidad_promedio": 3.0, "duplicacion": 0.0,
    "funciones": [{"nombre": "main", "linea": 1, "complejidad": 3,
                   "lineas": 10, "parametros": 0}],
    "hallazgos": [{"linea": 2, "columna": 5, "severidad": "style",
                   "regla": "unusedVariable", "mensaje": "Unused variable: x"}],
}


@unittest.skipIf(TestClient is None, "Faltan las dependencias de requirements.txt")
class PruebasApi(unittest.TestCase):
    def setUp(self):
        limitador.ingresos.reiniciar()
        limitador.inscripciones.reiniciar()
        motor = create_engine(
            "sqlite://", connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(motor)
        self.addCleanup(motor.dispose)
        self.Sesion = sessionmaker(motor, expire_on_commit=False)

        def bd_de_prueba():
            with self.Sesion() as bd:
                yield bd

        app.dependency_overrides[obtener_bd] = bd_de_prueba
        self.addCleanup(app.dependency_overrides.clear)
        # Sin `with`: así no se intenta conectar con PostgreSQL al iniciar.
        self.cliente = TestClient(app)

        with self.Sesion() as bd:
            bd.add(Usuario(codigo="docente", rol="docente", administrador=True,
                           clave=proteger_clave("clave-docente")))
            bd.commit()
        self.docente = self.acceder("docente", "clave-docente")
        self.curso = self.cliente.post(
            "/cursos", headers=self.docente,
            json={"nombre": "Programación I", "gestion": "1/2027"}).json()["id"]
        self.paralelo = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": "A",
                  "tipo": "experimental"}).json()["id"]
        for codigo in ("est-001", "est-002"):
            self.cliente.post(
                "/estudiantes", headers=self.docente,
                json={"grupo_id": self.paralelo, "codigo": codigo,
                      "clave": "clave-segura"})
        self.estudiante = self.acceder("est-001", "clave-segura")
        self.otro = self.acceder("est-002", "clave-segura")
        self.practica = self.cliente.post(
            "/practicas", headers=self.docente, json={
                "curso_id": self.curso,
                "titulo": "Suma", "enunciado": "Suma dos números.",
                "publicada": True,
                "casos": [
                    {"nombre": "visible", "entrada": "1 2", "salida": "3"},
                    {"nombre": "secreto", "entrada": "7 8", "salida": "15",
                     "oculto": True},
                ],
            }).json()["id"]

    def id_estudiante(self, codigo, cabecera=None, curso=None):
        lista = self.cliente.get(
            f"/estudiantes?curso_id={curso or self.curso}",
            headers=cabecera or self.docente).json()
        return next(u["id"] for u in lista if u["codigo"] == codigo)
    def acceder(self, codigo, clave):
        respuesta = self.cliente.post(
            "/acceso", json={"codigo": codigo, "clave": clave})
        return {"Authorization": f"Bearer {respuesta.json()['ficha']}"}

    def enviar(self):
        return self.cliente.post(
            "/entregas", headers=self.estudiante,
            json={"practica_id": self.practica, "codigo": "int main() {}"},
        ).json()

    def evaluar_pendiente(self, analisis=None, **simulacion):
        analisis = analisis or {"return_value": INFORME_ANALISIS}
        with patch.object(trabajador, "evaluar_practica", **simulacion), \
                patch.object(analisis_estatico, "analizar", **analisis):
            with self.Sesion() as bd:
                trabajador.evaluar_entrega(bd, trabajador.tomar_pendiente(bd))

    def evaluar_correcta(self, estado="evaluada", **opciones):
        numero = self.enviar()["id"]
        self.evaluar_pendiente(return_value={
            "estado": estado, "compilacion": {"mensajes": ""},
            "casos_superados": 0, "segundos_totales": 1.0, "casos": [],
        }, **opciones)
        return numero

    def ver_entrega(self, numero, cabecera):
        return self.cliente.get(f"/entregas/{numero}", headers=cabecera).json()

    def test_analisis_estatico_se_guarda_y_se_muestra(self):
        numero = self.evaluar_correcta()
        analisis = self.ver_entrega(
            numero, self.estudiante)["evaluacion"]["analisis"]
        self.assertEqual(analisis["total_alertas"], 1)
        self.assertEqual(analisis["hallazgos"][0]["regla"], "unusedVariable")
        self.assertEqual(analisis["complejidad_maxima"], 3)
        self.assertNotIn("fallo", analisis)
        lista = self.cliente.get("/entregas", headers=self.docente).json()
        self.assertEqual(lista[0]["alertas"], 1)

    def test_fallo_del_analisis_no_anula_la_evaluacion(self):
        numero = self.evaluar_correcta(
            analisis={"side_effect": ErrorDelSistema("falta la imagen")})
        datos = self.ver_entrega(numero, self.docente)
        self.assertEqual(datos["estado"], "evaluada")
        analisis = datos["evaluacion"]["analisis"]
        self.assertEqual(analisis["estado"], "fallo")
        self.assertIsNone(analisis["total_alertas"])
        self.assertIn("falta la imagen", analisis["fallo"])
        alumno = self.ver_entrega(numero, self.estudiante)
        self.assertNotIn("fallo", alumno["evaluacion"]["analisis"])

    def test_sin_analisis_si_no_compila(self):
        numero = self.evaluar_correcta(estado="no_compila")
        datos = self.ver_entrega(numero, self.docente)
        self.assertIsNone(datos["evaluacion"]["analisis"])

    def test_acceso_incorrecto_y_sin_sesion(self):
        mala = self.cliente.post(
            "/acceso", json={"codigo": "est-001", "clave": "otra"})
        self.assertEqual(mala.status_code, 401)
        self.assertEqual(self.cliente.get("/practicas").status_code, 401)

    def datos_practica(self, **cambios):
        datos = self.cliente.get(
            f"/practicas/{self.practica}", headers=self.docente).json()
        del datos["id"], datos["tiene_entregas"]
        datos.update(cambios)
        return datos

    def cambiar(self, datos, cabecera=None):
        return self.cliente.put(
            f"/practicas/{self.practica}", json=datos,
            headers=cabecera or self.docente)

    def test_editar_practica_sin_entregas(self):
        datos = self.datos_practica(titulo="Nueva")
        datos["casos"] = datos["casos"][:1]
        self.assertEqual(self.cambiar(datos).status_code, 204)
        despues = self.datos_practica()
        self.assertEqual(despues["titulo"], "Nueva")
        self.assertEqual(len(despues["casos"]), 1)

    def test_con_entregas_se_protegen_casos_y_limites(self):
        self.enviar()
        datos = self.datos_practica(titulo="Solo el título", publicada=False)
        self.assertEqual(self.cambiar(datos).status_code, 204)
        self.assertEqual(
            self.cambiar({**datos, "limite_segundos": 5}).status_code, 409)
        self.assertEqual(
            self.cambiar({**datos, "casos": datos["casos"][:1]}).status_code, 409)
        borrar = self.cliente.delete(
            f"/practicas/{self.practica}", headers=self.docente)
        self.assertEqual(borrar.status_code, 409)

    def test_eliminar_practica_sin_entregas(self):
        ruta = f"/practicas/{self.practica}"
        self.assertEqual(
            self.cliente.delete(ruta, headers=self.docente).status_code, 204)
        self.assertEqual(
            self.cliente.get(ruta, headers=self.docente).status_code, 404)

    def test_estudiante_no_usa_funciones_del_docente(self):
        entrega = self.enviar()["id"]
        ruta = f"/practicas/{self.practica}"
        intentos = [
            self.cambiar(self.datos_practica(), self.estudiante),
            self.cliente.delete(ruta, headers=self.estudiante),
            self.cliente.get(f"/estudiantes?curso_id={self.curso}",
                             headers=self.estudiante),
            self.cliente.patch("/estudiantes/3", headers=self.estudiante,
                               json={"clave": "otra-clave-larga"}),
            self.cliente.post(f"/entregas/{entrega}/reevaluar",
                              headers=self.estudiante),
        ]
        self.assertEqual({r.status_code for r in intentos}, {403})

    def test_filtros_no_revelan_entregas_ajenas(self):
        self.enviar()
        propias = self.cliente.get("/entregas", headers=self.docente).json()
        autor = propias[0]["usuario_id"]
        self.assertEqual(propias[0]["estudiante"], "est-001")
        ajenas = self.cliente.get(
            f"/entregas?usuario_id={autor}", headers=self.otro).json()
        self.assertEqual(ajenas, [])

    def test_filtro_por_grupo_y_cambio_de_paralelo(self):
        otro = self.cliente.post(
            "/grupos", headers=self.docente,
            json={"curso_id": self.curso, "nombre": "B",
                  "tipo": "control"}).json()["id"]
        self.enviar()
        ruta = f"/entregas?grupo_id={otro}"
        self.assertEqual(
            self.cliente.get(ruta, headers=self.docente).json(), [])
        lista = self.cliente.get(
            f"/estudiantes?curso_id={self.curso}", headers=self.docente).json()
        self.assertNotIn("clave", lista[0])
        numero = self.id_estudiante("est-001")
        self.cliente.put(
            f"/cursos/{self.curso}/estudiantes/{numero}", headers=self.docente,
            json={"grupo_id": otro}).raise_for_status()
        self.assertEqual(
            len(self.cliente.get(ruta, headers=self.docente).json()), 1)
    def test_cambiar_codigo_conserva_el_historial(self):
        self.enviar()
        numero = self.id_estudiante("est-001")
        ruta = f"/estudiantes/{numero}"
        repetido = self.cliente.patch(
            ruta, headers=self.docente, json={"codigo": "est-002"})
        self.assertEqual(repetido.status_code, 409)
        corto = self.cliente.patch(
            ruta, headers=self.docente, json={"codigo": "ab"})
        self.assertEqual(corto.status_code, 422)
        cambio = self.cliente.patch(
            ruta, headers=self.docente, json={"codigo": "  est-101  "})
        self.assertEqual(cambio.status_code, 204)

        # El código viejo ya no sirve; el nuevo conserva sus entregas.
        viejo = self.cliente.post(
            "/acceso", json={"codigo": "est-001", "clave": "clave-segura"})
        self.assertEqual(viejo.status_code, 401)
        nuevo = self.acceder("est-101", "clave-segura")
        entregas = self.cliente.get("/entregas", headers=nuevo).json()
        self.assertEqual(len(entregas), 1)

    def test_clave_nueva_cierra_sesiones(self):
        numero = self.id_estudiante("est-001")
        self.cliente.patch(f"/estudiantes/{numero}", headers=self.docente,
                           json={"clave": "clave-renovada"}).raise_for_status()
        self.assertEqual(self.cliente.get(
            "/practicas", headers=self.estudiante).status_code, 401)
        nueva = self.acceder("est-001", "clave-renovada")
        self.assertEqual(
            self.cliente.get("/practicas", headers=nueva).status_code, 200)

    def test_reevaluar_solo_fallos_del_sistema(self):
        ruta = f"/entregas/{self.enviar()['id']}/reevaluar"
        self.assertEqual(
            self.cliente.post(ruta, headers=self.docente).status_code, 409)
        self.evaluar_pendiente(side_effect=ErrorDelSistema("Docker cerrado"))
        self.assertEqual(
            self.cliente.post(ruta, headers=self.docente).status_code, 202)

    def test_salir_cierra_la_sesion(self):
        respuesta = self.cliente.post("/salir", headers=self.estudiante)
        self.assertEqual(respuesta.status_code, 204)
        despues = self.cliente.get("/practicas", headers=self.estudiante)
        self.assertEqual(despues.status_code, 401)

    def test_estudiante_no_crea_usuarios(self):
        respuesta = self.cliente.post(
            "/estudiantes", headers=self.estudiante,
            json={"grupo_id": self.paralelo, "codigo": "intruso",
                  "clave": "clave-segura"})
        self.assertEqual(respuesta.status_code, 403)

    def test_casos_ocultos_en_la_practica(self):
        ruta = f"/practicas/{self.practica}"
        alumno = self.cliente.get(ruta, headers=self.estudiante).json()["casos"]
        self.assertIn("salida", alumno[0])
        self.assertNotIn("salida", alumno[1])
        self.assertNotIn("entrada", alumno[1])
        docente = self.cliente.get(ruta, headers=self.docente).json()["casos"]
        self.assertEqual(docente[1]["salida"], "15")

    def test_intentos_correlativos(self):
        self.assertEqual(self.enviar()["intento"], 1)
        self.assertEqual(self.enviar()["intento"], 2)

    def test_entrega_ajena_no_se_ve(self):
        ruta = f"/entregas/{self.enviar()['id']}"
        self.assertEqual(
            self.cliente.get(ruta, headers=self.otro).status_code, 404)
        self.assertEqual(
            self.cliente.get("/entregas", headers=self.otro).json(), [])

    def test_resultado_guardado_sin_revelar_casos_ocultos(self):
        numero = self.enviar()["id"]
        caso = {"veredicto": "correcto", "salida_obtenida": "3\x00",
                "errores": "", "segundos": 0.1}
        self.evaluar_pendiente(return_value={
            "estado": "evaluada", "compilacion": {"mensajes": ""},
            "casos_superados": 2, "segundos_totales": 1.0,
            "casos": [caso, caso],
        })
        datos = self.cliente.get(
            f"/entregas/{numero}", headers=self.estudiante).json()
        self.assertEqual(datos["estado"], "evaluada")
        visible, secreto = datos["evaluacion"]["casos"]
        self.assertNotIn("\x00", visible["salida_obtenida"])
        self.assertEqual(secreto["veredicto"], "correcto")
        for campo in ("entrada", "salida_esperada", "salida_obtenida", "errores"):
            self.assertNotIn(campo, secreto)

    def test_fallo_del_sistema_se_registra(self):
        numero = self.enviar()["id"]
        self.evaluar_pendiente(side_effect=ErrorDelSistema("Docker cerrado"))
        ruta = f"/entregas/{numero}"
        docente = self.cliente.get(ruta, headers=self.docente).json()
        self.assertEqual(docente["estado"], "error_sistema")
        self.assertIn("Docker cerrado", docente["evaluacion"]["fallo_sistema"])
        alumno = self.cliente.get(ruta, headers=self.estudiante).json()
        self.assertNotIn("fallo_sistema", alumno["evaluacion"])


if __name__ == "__main__":
    unittest.main()
