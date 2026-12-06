# Evaluador de prácticas de programación

Prototipo: compila una entrega en C++ dentro de un contenedor Docker aislado y
la compara con casos de prueba. Tiene API, base de datos y páginas web para el
estudiante y el docente.

## Organización

```text
backend/            todo el código en Python
  api/              API y trabajador
    rutas/          acceso, usuarios, practicas, entregas
  evaluador/        compilación y ejecución aislada
  practicas/        práctica y entregas de ejemplo
  resultados/       informes de la línea de comandos
  tests/            pruebas
  evaluar.py        evaluación desde la línea de comandos
  requirements.txt
frontend/src/       páginas web en Vue
  assets/           estilos
  components/       piezas reutilizables
  router/           rutas y permisos de navegación
  services/         llamadas a la API
  store/            sesión
  types/            tipos de datos
  utils/            textos y formatos
  views/            pantallas (estudiante/ y docente/)
docker-compose.yml  base de datos
```

## Requisitos

- Python 3.10 o posterior
- Node.js 22.12 o posterior
- Docker Desktop abierto
- La imagen del compilador: `docker pull gcc:14`

## Primera vez

Desde la carpeta del proyecto:

```powershell
docker compose up -d --wait

cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker build -t evaluador-analisis:1 analisis      # herramientas de análisis
.\.venv\Scripts\python.exe -m api.crear_docente docente
.\.venv\Scripts\python.exe -m api.datos_ejemplo   # opcional: estudiante y práctica

cd ..\frontend
npm install
```

## Iniciar

Primero la base de datos, desde la carpeta del proyecto: `docker compose up -d`.
Luego tres terminales:

| Terminal | Carpeta | Comando |
|---|---|---|
| API | `backend` | `.\.venv\Scripts\python.exe -m uvicorn api.principal:app --reload` |
| Trabajador | `backend` | `.\.venv\Scripts\python.exe -m api.trabajador` |
| Web | `frontend` | `npm run dev` |

- Web: http://localhost:5173
- Documentación de la API: http://127.0.0.1:8000/docs

Para saber qué está funcionando y qué falta, desde la carpeta del proyecto:
`powershell -ExecutionPolicy Bypass -File .\verificar.ps1`

## Cuentas y registro de estudiantes

No hay claves predefinidas. La cuenta del docente se crea con
`python -m api.crear_docente`.

**Los estudiantes se registran solos:**

1. El docente abre **Estudiantes**, crea un **código de inscripción** para cada
   paralelo y pulsa **Copiar enlace**.
2. Entrega el enlace o el código en clase.
3. El estudiante se registra con su correo (cualquiera, no se verifica), una
   clave, el código y la aceptación del consentimiento.
4. Ingresa después con su correo. El sistema le asigna un código anónimo
   (`est-014`) que es el que se usa en todos los análisis.

El código decide el grupo del estudiante. El docente puede desactivarlo o fijar
una fecha de vencimiento, y también bloquear cuentas.

**Corregir errores** (en la pantalla Estudiantes):

- Grupos: se puede corregir el nombre siempre. El tipo (experimental o de
  control) solo cambia mientras los estudiantes del grupo no tengan entregas, para
  no alterar la comparación. Solo se elimina un grupo sin estudiantes ni códigos.
- Códigos de inscripción: se puede cambiar la fecha de vencimiento y desactivarlos.
  Se eliminan solo si nadie se registró con ellos.
- Estudiantes: se puede corregir el código, el correo y la clave, mover de grupo y
  bloquear. El historial no se pierde. Las cuentas creadas manualmente no tienen
  correo.

- El correo se guarda aparte de los datos de investigación y no aparece en los
  paneles, las entregas ni las exportaciones.
- **El texto de consentimiento es un borrador.** Debe reemplazarse por el
  aprobado por tu director o comité de ética en `backend/api/consentimiento.py`,
  cambiando también `VERSION`.
- Tras 5 claves erróneas seguidas en una cuenta, se bloquea el ingreso por 10
  minutos. Tras 20 códigos de inscripción erróneos, se bloquea el registro por 10
  minutos para todos.
- Los estudiantes necesitan una dirección web accesible desde sus equipos; con
  `localhost` solo funciona en este computador.

Para cambiar la clave de cualquier cuenta, desde `backend`:
`.\.venv\Scripts\python.exe -m api.cambiar_clave <codigo>`. El docente también puede
cambiar la de un estudiante en la web. Puedes ingresar con el correo o con el
código anónimo.

## Funciones del docente

- Crear, editar, duplicar, publicar y eliminar prácticas. Con entregas
  registradas no se pueden cambiar casos ni límites, ni eliminar la práctica.
- Crear grupos, registrar estudiantes, cambiar su grupo o su clave.
- Filtrar y revisar entregas, y volver a evaluar las que fallaron por el sistema.

## Análisis estático

Cuando una entrega compila, se analiza sin ejecutarla, en un contenedor aislado:

| Medida | Herramienta |
|---|---|
| Alertas (error, advertencia, estilo, rendimiento, portabilidad) | Cppcheck 2.17.1 |
| Complejidad ciclomática por función y líneas de código | Lizard 1.26.1 |
| Código repetido: porcentaje de fragmentos iguales, sin contar nombres de variables, desde 70 elementos | Lizard 1.26.1 |

- Las advertencias del compilador se guardan aparte y no cuentan como alertas.
- Las entregas que no compilan no se analizan.
- Si el análisis falla, la evaluación se conserva y las medidas quedan vacías.
- Para analizar lo pendiente o fallido, desde `backend`:
  `.\.venv\Scripts\python.exe -m api.analizar_pendientes`
- Las versiones y reglas deben mantenerse fijas durante la validación. Si se
  cambian, usa una etiqueta nueva de la imagen en `evaluador/analisis.py`.

## Retroalimentación con IA

Un modelo de lenguaje redacta un borrador y **el docente lo revisa antes de que
el estudiante lo vea**. Se usa la API de Claude (de pago por uso).

### Configurar la clave

1. Crea una cuenta y una clave de API en https://platform.claude.com y agrega saldo.
2. Desde `backend`: `Copy-Item .env.example .env`
3. Abre `backend\.env`, escribe la clave después de `ANTHROPIC_API_KEY=` y guarda.
4. Reinicia el trabajador. Debe mostrar `IA activa con el modelo ...`.

No compartas `.env`. Sin clave, las retroalimentaciones quedan en cola; al
configurarla se generan las pendientes.

### Cómo funciona

- Se genera para cada entrega evaluada o que no compila, excepto las del grupo de
  control y las de cuentas docentes.
- Se envían el enunciado, el código sin comentarios, los resultados, los mensajes
  del compilador y el análisis. No se envía el código del estudiante como
  identificador. De los casos ocultos solo van el nombre y el veredicto.
- El docente valora cada observación de la IA como correcta o incorrecta, puede
  editarla y agregar las suyas. Las incorrectas no se muestran. Lo publicado no
  se modifica.
- Se guardan el texto original de la IA, el modelo, la versión de las
  instrucciones, los tokens y la fecha de publicación.
- `IA_LIMITE_DIARIO` limita las llamadas por día. `MODELO_IA` elige el modelo.
- Con algunos modelos, si la API declina una petición la atiende otro modelo; el
  que respondió queda guardado.
- Si cambias las instrucciones (`backend/ia/contexto.py`), cambia `VERSION`. No
  cambies modelo ni instrucciones durante la validación.

## Panel del docente

Es la primera pantalla del docente. Se filtra por grupo, práctica y fechas de
envío (hora de Bolivia). Solo cuenta entregas de estudiantes y usa el grupo
actual de cada uno.

| Cifra | Cómo se calcula | Indicador |
|---|---|---|
| Evaluaciones sin fallos del sistema | Sobre todas las ejecuciones, incluidas las repetidas | 1.1.1 |
| Casos superados por entrega | Promedio de porcentajes; no compilar cuenta 0 | 1.1.2 |
| Alertas por entrega | Promedio de las entregas analizadas | 1.2.1 |
| Observaciones de la IA correctas | Solo retroalimentaciones publicadas | 1.3.1 |
| Tiempo hasta la retroalimentación | Mediana y promedio entre envío y publicación | 2.1.1 |
| Errores frecuentes | Entregas y estudiantes con cada resultado o alerta | 2.2.2 |

## Panel del estudiante

Es la pantalla de inicio del estudiante. Muestra solo lo propio, sin
clasificaciones ni comparaciones: prácticas resueltas y por hacer, últimas
retroalimentaciones publicadas, últimos intentos y errores que más repite. El
grupo de control ve el mismo panel, sin retroalimentación porque no la recibe.

## Evaluar sin la web

Desde `backend`:

```powershell
python evaluar.py practicas/suma/practica.json practicas/suma/ejemplos/correcto.cpp
```

Cada evaluación guarda un informe JSON en `resultados/`. Para una práctica nueva,
copia `practicas/suma/practica.json` y cambia el título, el enunciado y los casos.

## Pruebas

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests

cd ..\frontend
npm run build    # revisa los tipos y genera frontend/dist
```

## Restricciones de cada contenedor

Sin red, sin privilegios, sistema de archivos de solo lectura (salvo `/tmp` y,
al compilar, la carpeta de salida), y límites de tiempo, memoria, procesos y salida.

## Notas

- La base PostgreSQL escucha en el puerto 5433. Su clave por defecto es solo para
  desarrollo; para cambiarla antes de crear la base, define `CLAVE_BD` y `URL_BD`.
- Las tablas se crean al iniciar, pero un cambio posterior en un modelo no
  modifica las tablas existentes (aún no hay migraciones).
- El servidor de desarrollo reenvía `/api` a FastAPI; para publicar la aplicación
  habrá que configurar ese reenvío en el servidor web y usar HTTPS.

## Pendiente

Calificaciones,
pruebas académicas, encuestas, otros lenguajes y más pruebas de seguridad (por
ejemplo, limitar los intentos de acceso).
