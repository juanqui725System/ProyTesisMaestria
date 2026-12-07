"""Los cinco lenguajes: adaptadores, comentarios, análisis y ejecución real.

Las pruebas con Docker se omiten si falta la imagen del lenguaje. Para tenerlas
todas: backend/lenguajes/construir.ps1 y docker build -t evaluador-analisis:2
analisis.
"""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as Ns

from evaluador import analisis, contenedor
from evaluador.adaptadores import ADAPTADORES, LENGUAJES
from evaluador.evaluacion import cargar_practica, evaluar_practica

try:
    import test_api
    from api import analisis_estatico, trabajador
    from api.esquemas import PracticaNueva
    from ia.contexto import construir_mensaje, quitar_comentarios
    DISPONIBLE = True
except ImportError:
    DISPONIBLE = False

RAIZ = Path(__file__).resolve().parent.parent
SUMA = RAIZ / "practicas" / "suma"
EXTENSION = {"cpp": "cpp", "python": "py", "java": "java", "csharp": "cs",
             "pascal": "pas"}


def hay_imagen(lenguaje):
    try:
        contenedor.verificar_imagen(ADAPTADORES[lenguaje].imagen)
        return True
    except contenedor.ErrorDelSistema:
        return False


def ejemplo(lenguaje, nombre):
    carpeta = SUMA / "ejemplos" / ("" if lenguaje == "cpp" else lenguaje)
    return carpeta / f"{nombre}.{EXTENSION[lenguaje]}"


class PruebasAdaptadores(unittest.TestCase):
    def test_hay_cinco_lenguajes_con_nombre(self):
        self.assertEqual(
            set(ADAPTADORES), {"cpp", "python", "java", "csharp", "pascal"})
        self.assertEqual(LENGUAJES["csharp"], "C#")

    def test_cada_adaptador_esta_completo(self):
        for clave, a in ADAPTADORES.items():
            with self.subTest(clave):
                self.assertTrue(a.imagen and a.archivo_fuente)
                self.assertTrue(a.compilar and a.ejecutar)
                self.assertGreater(a.procesos, 0)
                # Todo se lee de /src y se escribe en /work, nunca en otro lado.
                self.assertIn("/work", " ".join(a.compilar + a.ejecutar))

    def test_limites_del_contenedor_se_aplican(self):
        args = contenedor.argumentos_docker(
            "x", "img", ("a",), [], 256, 2, procesos=300, archivo_mb=7,
            tmp_mb=99)
        self.assertIn("300", args)
        self.assertIn("fsize=%d" % (7 * 1024 * 1024), args)
        self.assertIn("/tmp:rw,size=99m", args)
        for restriccion in ("--network", "--read-only", "--cap-drop"):
            self.assertIn(restriccion, args)
        self.assertEqual(args[args.index("--network") + 1], "none")

    def test_los_limites_por_defecto_no_cambian(self):
        args = contenedor.argumentos_docker("x", "gcc:14", ("a",), [], 256, 2)
        self.assertEqual(args[args.index("--pids-limit") + 1], "64")
        self.assertIn("fsize=52428800", args)
        self.assertIn("/tmp:rw,size=64m", args)


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasComentarios(unittest.TestCase):
    def test_python_quita_comentarios_y_conserva_cadenas(self):
        codigo = ("x = 1  # Ana Perez\ns = 'a # b'\n\"\"\"doc\"\"\"\n"
                  "# registro 123\n")
        limpio = quitar_comentarios(codigo, "python")
        self.assertNotIn("Ana", limpio)
        self.assertNotIn("registro", limpio)
        self.assertIn("'a # b'", limpio)
        self.assertEqual(limpio.count("\n"), codigo.count("\n"))

    def test_pascal_quita_las_tres_formas(self):
        codigo = "begin { Ana }\n(* otro\n nombre *) // Luis\nwriteln('{x}');\nend."
        limpio = quitar_comentarios(codigo, "pascal")
        for nombre in ("Ana", "otro", "nombre", "Luis"):
            self.assertNotIn(nombre, limpio)
        self.assertIn("'{x}'", limpio)
        self.assertEqual(limpio.count("\n"), codigo.count("\n"))

    def test_java_y_csharp_como_cpp(self):
        for lenguaje in ("java", "csharp"):
            limpio = quitar_comentarios("int a; // Ana\n/* b */ int c;", lenguaje)
            self.assertNotIn("Ana", limpio)

    def test_el_mensaje_a_la_ia_usa_el_lenguaje_de_la_entrega(self):
        datos = {"enunciado": "x", "lenguaje": "python", "codigo": "a = 1 # Ana",
                 "estado": "evaluada", "casos": [], "mensajes_compilacion": "",
                 "analisis": None}
        mensaje = construir_mensaje(datos)
        self.assertNotIn("Ana", mensaje)
        self.assertIn('lenguaje="python"', mensaje)


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasConfiguracion(unittest.TestCase):
    def test_la_api_acepta_los_cinco_lenguajes(self):
        for lenguaje in ADAPTADORES:
            practica = PracticaNueva(
                curso_id=1, titulo="t", enunciado="e", lenguaje=lenguaje,
                casos=[{"nombre": "c", "entrada": "", "salida": ""}])
            self.assertEqual(practica.lenguaje, lenguaje)
        with self.assertRaises(ValueError):
            PracticaNueva(curso_id=1, titulo="t", enunciado="e", lenguaje="ruby",
                          casos=[{"nombre": "c", "entrada": "", "salida": ""}])

    def test_pascal_no_tiene_analisis_estatico(self):
        self.assertNotIn("pascal", analisis.LENGUAJES)
        self.assertIsNone(
            analisis_estatico.crear_analisis(Ns(lenguaje="pascal", codigo="")))


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasEjecucionReal(unittest.TestCase):
    """Un programa correcto, uno con error lógico y uno que no compila."""

    def evaluar(self, lenguaje, nombre, **cambios):
        practica = cargar_practica(SUMA / "practica.json")
        practica.update(lenguaje=lenguaje, **cambios)
        return evaluar_practica(practica, ejemplo(lenguaje, nombre))

    def comprobar(self, lenguaje):
        if not hay_imagen(lenguaje):
            self.skipTest(f"Falta la imagen de {lenguaje}")
        correcto = self.evaluar(lenguaje, "correcto")
        self.assertEqual(correcto["estado"], "evaluada")
        self.assertEqual(correcto["casos_superados"], correcto["casos_totales"])

        logico = self.evaluar(lenguaje, "error_logico")
        self.assertEqual(logico["casos_superados"], 0)
        self.assertEqual(
            {c["veredicto"] for c in logico["casos"]}, {"salida_incorrecta"})

        roto = self.evaluar(lenguaje, "no_compila")
        self.assertEqual(roto["estado"], "no_compila")
        mensaje = roto["compilacion"]["mensajes"].strip()
        self.assertTrue(mensaje)
        self.assertNotIn("Free Pascal Compiler version", mensaje)

    def test_python(self):
        self.comprobar("python")

    def test_java(self):
        self.comprobar("java")

    def test_csharp(self):
        self.comprobar("csharp")

    def test_pascal(self):
        self.comprobar("pascal")

    def test_un_bucle_infinito_se_corta_por_tiempo(self):
        for lenguaje in ("python", "java", "csharp", "pascal"):
            if not hay_imagen(lenguaje):
                continue
            with self.subTest(lenguaje):
                practica = cargar_practica(SUMA / "practica.json")
                practica.update(
                    lenguaje=lenguaje, limite_segundos=1,
                    casos=practica["casos"][:1])
                informe = evaluar_practica(
                    practica, ejemplo(lenguaje, "bucle_infinito"))
                self.assertEqual(
                    informe["casos"][0]["veredicto"], "tiempo_agotado")

    def test_python_la_sintaxis_se_revisa_sin_ejecutar(self):
        if not hay_imagen("python"):
            self.skipTest("Falta la imagen de python")
        informe = self.evaluar("python", "no_compila")
        self.assertIn("línea 2", informe["compilacion"]["mensajes"])


# Programas que intentan algo prohibido y escriben BLOQUEADO si no lo consiguen.
PRUEBAS_DE_AISLAMIENTO = {
    "python": {
        "red": (
            "import socket\n"
            "try:\n"
            "    socket.create_connection(('1.1.1.1', 80), timeout=2)\n"
            "    print('PERMITIDO')\n"
            "except OSError:\n"
            "    print('BLOQUEADO')\n"
        ),
        "escritura": (
            "try:\n"
            "    open('/etc/prueba', 'w')\n"
            "    print('PERMITIDO')\n"
            "except OSError:\n"
            "    print('BLOQUEADO')\n"
        ),
        "procesos": (
            "import os\n"
            "hijos = 0\n"
            "try:\n"
            "    for _ in range(2000):\n"
            "        if os.fork() == 0:\n"
            "            import time; time.sleep(3); os._exit(0)\n"
            "        hijos += 1\n"
            "except OSError:\n"
            "    pass\n"
            "print('BLOQUEADO' if hijos < 2000 else 'PERMITIDO')\n"
        ),
    },
    "java": {
        "red": (
            "public class Main { public static void main(String[] a) {\n"
            "  try { new java.net.Socket().connect("
            "new java.net.InetSocketAddress(\"1.1.1.1\", 80), 2000);\n"
            "    System.out.println(\"PERMITIDO\");\n"
            "  } catch (Exception e) { System.out.println(\"BLOQUEADO\"); }\n"
            "} }\n"
        ),
        "escritura": (
            "public class Main { public static void main(String[] a) {\n"
            "  try { new java.io.FileWriter(\"/etc/prueba\").close();\n"
            "    System.out.println(\"PERMITIDO\");\n"
            "  } catch (Exception e) { System.out.println(\"BLOQUEADO\"); }\n"
            "} }\n"
        ),
    },
    "csharp": {
        "red": (
            "try {\n"
            "  using var c = new System.Net.Sockets.TcpClient();\n"
            "  c.ConnectAsync(\"1.1.1.1\", 80).Wait(2000);\n"
            "  Console.WriteLine(c.Connected ? \"PERMITIDO\" : \"BLOQUEADO\");\n"
            "} catch (Exception) { Console.WriteLine(\"BLOQUEADO\"); }\n"
        ),
        "escritura": (
            "try { File.WriteAllText(\"/etc/prueba\", \"x\");"
            " Console.WriteLine(\"PERMITIDO\"); }\n"
            "catch (Exception) { Console.WriteLine(\"BLOQUEADO\"); }\n"
        ),
    },
    "pascal": {
        "escritura": (
            "program P;\nvar f: text;\nbegin\n"
            "  {$I-} assign(f, '/etc/prueba'); rewrite(f); {$I+}\n"
            "  if IOResult = 0 then writeln('PERMITIDO') else writeln('BLOQUEADO');\n"
            "end.\n"
        ),
    },
}


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasAislamiento(unittest.TestCase):
    """Los límites de seguridad valen igual en todos los lenguajes."""

    def ejecutar(self, lenguaje, codigo):
        practica = {
            "titulo": "aislamiento", "lenguaje": lenguaje, "limite_segundos": 5,
            "casos": [{"nombre": "x", "entrada": "", "salida": "BLOQUEADO\n"}],
        }
        with tempfile.TemporaryDirectory() as carpeta:
            fuente = Path(carpeta, f"p.{EXTENSION[lenguaje]}")
            fuente.write_text(codigo, encoding="utf-8")
            informe = evaluar_practica(practica, fuente)
        self.assertEqual(informe["estado"], "evaluada", informe["compilacion"])
        return informe["casos"][0]

    def test_ningun_lenguaje_sale_a_la_red_ni_escribe_fuera_de_su_carpeta(self):
        for lenguaje, pruebas in PRUEBAS_DE_AISLAMIENTO.items():
            if not hay_imagen(lenguaje):
                continue
            for nombre, codigo in pruebas.items():
                with self.subTest(lenguaje=lenguaje, prueba=nombre):
                    caso = self.ejecutar(lenguaje, codigo)
                    self.assertEqual(
                        caso["salida_obtenida"].strip(), "BLOQUEADO", caso)


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasAnalisisPorLenguaje(unittest.TestCase):
    def setUp(self):
        try:
            contenedor.verificar_imagen(analisis.IMAGEN)
        except contenedor.ErrorDelSistema:
            self.skipTest("Falta la imagen evaluador-analisis")

    def analizar(self, lenguaje, codigo):
        with tempfile.TemporaryDirectory() as carpeta:
            fuente = Path(carpeta, f"p.{EXTENSION[lenguaje]}")
            fuente.write_text(codigo, encoding="utf-8")
            return analisis.analizar(lenguaje, fuente)

    def test_python_detecta_errores_probables(self):
        informe = self.analizar(
            "python", "import os\nx = 1\nif x == None:\n    print(y)\n")
        reglas = {h["regla"]: h["severidad"] for h in informe["hallazgos"]}
        self.assertEqual(reglas["F401"], "warning")
        self.assertEqual(reglas["F821"], "error")
        self.assertEqual(reglas["E711"], "style")
        self.assertEqual(informe["total_alertas"], 3)
        self.assertIn("ruff", informe["herramientas"])

    def test_python_limpio(self):
        informe = analisis.analizar("python", ejemplo("python", "correcto"))
        self.assertEqual(informe["total_alertas"], 0)

    def test_java_y_csharp_solo_tienen_metricas(self):
        for lenguaje in ("java", "csharp"):
            with self.subTest(lenguaje):
                informe = analisis.analizar(lenguaje, ejemplo(lenguaje, "correcto"))
                self.assertIsNone(informe["total_alertas"])
                self.assertEqual(informe["hallazgos"], [])
                self.assertGreater(informe["lineas_codigo"], 0)

    def test_cpp_sigue_igual(self):
        informe = analisis.analizar("cpp", ejemplo("cpp", "correcto"))
        self.assertEqual(informe["total_alertas"], 0)

    def test_un_lenguaje_sin_analizador_se_rechaza(self):
        with self.assertRaises(contenedor.ErrorDelSistema):
            analisis.analizar("pascal", ejemplo("pascal", "correcto"))


@unittest.skipIf(not DISPONIBLE, "Faltan dependencias")
class PruebasDePuntaAPunta(unittest.TestCase):
    """Práctica en Python creada por el docente, entrega del estudiante,
    evaluación real en Docker, análisis, nota y exportación."""

    acceder = lambda self, *a: test_api.PruebasApi.acceder(self, *a)

    def setUp(self):
        if not hay_imagen("python"):
            self.skipTest("Falta la imagen de python")
        try:
            contenedor.verificar_imagen(analisis.IMAGEN)
        except contenedor.ErrorDelSistema:
            self.skipTest("Falta la imagen evaluador-analisis")
        test_api.PruebasApi.setUp(self)

    def crear_practica(self, lenguaje):
        practica = cargar_practica(SUMA / "practica.json")
        respuesta = self.cliente.post("/practicas", headers=self.docente, json={
            "curso_id": self.curso, "titulo": f"Suma en {lenguaje}",
            "enunciado": practica["enunciado"], "lenguaje": lenguaje,
            "publicada": True, "casos": practica["casos"]})
        self.assertEqual(respuesta.status_code, 201, respuesta.text)
        return respuesta.json()["id"]

    def entregar_y_evaluar(self, practica_id, codigo):
        enviada = self.cliente.post(
            "/entregas", headers=self.estudiante,
            json={"practica_id": practica_id, "codigo": codigo})
        self.assertEqual(enviada.status_code, 202, enviada.text)
        with self.Sesion() as bd:
            trabajador.evaluar_entrega(bd, trabajador.tomar_pendiente(bd))
        return self.cliente.get(
            f"/entregas/{enviada.json()['id']}", headers=self.docente).json()

    def test_python_correcto(self):
        numero = self.crear_practica("python")
        entrega = self.entregar_y_evaluar(
            numero, ejemplo("python", "correcto").read_text(encoding="utf-8"))
        self.assertEqual(entrega["lenguaje"], "python")
        self.assertEqual(entrega["estado"], "evaluada")
        evaluacion = entrega["evaluacion"]
        self.assertEqual(
            evaluacion["casos_superados"], evaluacion["casos_totales"])
        self.assertEqual(evaluacion["analisis"]["total_alertas"], 0)
        self.assertIn("ruff", evaluacion["analisis"]["herramientas"])
        # La nota del sistema se calcula igual que para C++.
        self.cliente.put(f"/entregas/{entrega['id']}/nota",
                         headers=self.docente, json={"nota": 100})
        nota = self.cliente.get(
            f"/entregas/{entrega['id']}", headers=self.docente).json()["nota"]
        self.assertEqual(nota["sistema"]["total"], 100.0)
        exportado = self.cliente.get(
            f"/exportar/entregas?curso_id={self.curso}", headers=self.docente
        ).content.decode("utf-8-sig")
        self.assertIn(",python,", exportado)

    def test_python_con_error_de_sintaxis(self):
        numero = self.crear_practica("python")
        entrega = self.entregar_y_evaluar(numero, "print(1\n")
        self.assertEqual(entrega["estado"], "no_compila")
        self.assertIn("SyntaxError", entrega["evaluacion"]["mensajes_compilacion"])
        self.assertIsNone(entrega["evaluacion"]["analisis"])

    def test_pascal_se_evalua_sin_analisis(self):
        if not hay_imagen("pascal"):
            self.skipTest("Falta la imagen de pascal")
        numero = self.crear_practica("pascal")
        entrega = self.entregar_y_evaluar(
            numero, ejemplo("pascal", "correcto").read_text(encoding="utf-8"))
        self.assertEqual(entrega["estado"], "evaluada")
        self.assertIsNone(entrega["evaluacion"]["analisis"])  # sin medir


if __name__ == "__main__":
    unittest.main()
