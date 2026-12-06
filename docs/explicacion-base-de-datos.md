# Cómo está organizada la base de datos y por qué

Guía para entender el modelo entidad-relación sin conocimientos previos. Úsala
junto con la imagen `modelo-er.png`.

## 1. Conceptos básicos

Una base de datos relacional es un conjunto de **tablas**, parecidas a hojas de
Excel con reglas más estrictas.

| Concepto | Qué es | Ejemplo |
|---|---|---|
| Tabla | Una lista de cosas del mismo tipo | `usuarios` |
| Fila | Un elemento de esa lista | El estudiante `est-001` |
| Columna | Un dato de cada elemento | `codigo`, `rol` |
| Clave primaria (PK) | Columna que identifica una fila sin repetirse. Aquí siempre es un número `id` | El usuario 7 |
| Clave foránea (FK) | Columna que guarda el `id` de una fila de otra tabla. Así se **relacionan** | `entregas.usuario_id = 7` significa "esta entrega es del usuario 7" |
| Único (UK) | Columna cuyo valor no puede repetirse | No puede haber dos usuarios con el mismo `codigo` |

### Por qué hay muchas tablas y no una sola

Imagina una sola hoja con todo. Cada vez que un estudiante envía código, se
repetirían su código, su grupo y el enunciado de la práctica. Si hubiera que
corregir un dato, habría que cambiarlo en cientos de filas, y sería fácil
olvidar alguna.

La regla es: **cada dato se guarda una sola vez, en la tabla que le corresponde,
y las demás lo señalan con un número**. Por eso una entrega no copia el
enunciado: solo dice "es de la práctica 3".

### Cómo leer las líneas del diagrama

Cada extremo de una línea indica **cuántos** hay de ese lado:

| Símbolo | Significa |
|---|---|
| `\|\|` | Exactamente uno |
| `o\|` | Cero o uno (es opcional) |
| `o{` | Cero, uno o muchos |
| `\|{` | Uno o muchos (al menos uno) |

`grupos ||--o{ usuarios` se lee: **un grupo tiene cero o muchos usuarios, y cada
usuario pertenece a un solo grupo**. Esto se llama relación **uno a muchos**.

## 2. La historia completa de una entrega

Las tablas se entienden mejor siguiendo lo que pasa cuando `est-001` envía su
solución a la práctica "Suma":

1. El docente creó la práctica y sus casos de prueba. Se guardaron en
   `practicas` y `casos_prueba`.
2. El estudiante ingresó. Se creó una fila en `sesiones`.
3. Envió su código. Se creó una fila en `entregas` con estado `pendiente`.
4. El trabajador tomó la entrega, la compiló y ejecutó los casos. Se creó **una
   fila en `evaluaciones`** y **una fila por caso en `resultados_caso`**.
5. Como el código compiló, se analizó. Se creó **una fila en `analisis`** y **una
   fila por alerta en `hallazgos`**.
6. La IA redactó un borrador. Se creó **una fila en `retroalimentaciones`** y
   **una por observación en `observaciones`**.
7. El docente revisó y publicó. Se completó `publicada` y el estudiante pudo
   verla.

Todo queda enlazado con números: la observación apunta a la retroalimentación, esta a
la evaluación, esta a la entrega, y la entrega al estudiante y a la práctica.

## 3. Las 17 tablas, una por una

### cursos

**Para qué sirve:** representar una materia en una gestión, por ejemplo
*Programación I, 1/2027*. Es lo que permite usar el sistema con otras materias y
otros docentes: todo lo demás cuelga de un curso.

| Columna | Detalle |
|---|---|
| `nombre`, `gestion` | Juntos son únicos: no puede haber dos "Programación I 1/2027" |
| `activo` | Un curso archivado deja de verse, pero conserva todos sus datos |
| `mostrar_nombres` | Si es falso, el docente ve solo códigos anónimos al revisar |

**Por qué existe:** antes todo era de un solo curso. Con esta tabla, las
prácticas, los paralelos y los estudiantes de una materia no se mezclan con los de
otra, y el semestre siguiente se crea un curso nuevo sin tocar el anterior.

**`mostrar_nombres`:** en la revisión de entregas, ver el nombre del estudiante
puede influir en cómo se juzga una respuesta. Por defecto está apagado, y el
docente decide por curso.

---

### curso_docentes

**Para qué sirve:** indicar qué docentes dictan cada curso.

Es una **tabla intermedia**: un curso puede tener varios docentes, y un docente
puede dictar varios cursos (relación de muchos a muchos). Cada fila es una pareja
(curso, docente). Su clave primaria es la combinación de ambas columnas, así que
la misma pareja no se repite.

**Regla importante:** cada docente solo accede a los datos de sus cursos. Si pide
un curso ajeno, el sistema responde que no existe, para no revelar que existe. El
administrador ve todos los cursos.

---

### grupos (paralelos)

**Para qué sirve:** representar un paralelo de un curso. Además cumple el papel de
**condición del estudio**: su tipo es `experimental` o `control`.

| Columna | Detalle |
|---|---|
| `curso_id` | A qué curso pertenece |
| `nombre` | Por ejemplo "A". Es único **dentro del curso**, no en todo el sistema |
| `tipo` | `experimental` recibe retroalimentación de la IA; `control` no |

**Por qué el nombre es único por curso:** dos cursos distintos pueden tener un
paralelo "A". Antes el nombre era único en todo el sistema, y se cambió al
agregar cursos.

**Por qué el tipo es del paralelo y no del estudiante:** así el docente asigna la
condición por paralelo, como exige un diseño cuasi-experimental, y no puede
cambiarse una vez que hay entregas.

---

### matriculas

**Para qué sirve:** indicar en qué paralelo está cada estudiante. Reemplaza a la
antigua columna `grupo_id` de `usuarios`.

| Columna | Detalle |
|---|---|
| `usuario_id`, `grupo_id` | El estudiante y su paralelo. La pareja es única |
| `activa` | Si es falso, el docente lo retiró del curso |
| `codigo_inscripcion_id` | Con qué código de inscripción entró, si fue así |

**Por qué una tabla y no una columna:** un estudiante puede estar en **varios
cursos** a la vez o en semestres distintos, con la misma cuenta. Cada inscripción
es una fila.

**Retirar no borra:** el estudiante pierde acceso a las prácticas de ese curso,
pero conserva su historial y sus otros cursos. Antes se bloqueaba la cuenta
completa, lo cual habría afectado a los demás docentes.

**Detalle importante para tu investigación:** una misma persona puede ser de
control en un curso y experimental en otro. Por eso la condición se determina por
el paralelo **del curso de la práctica**, no por el estudiante.

---
### usuarios

**Para qué sirve:** guardar las cuentas de estudiantes y docentes **sin datos
personales**. Todas las tablas de resultados apuntan a esta.

| Columna | Detalle |
|---|---|
| `id` | Número interno, que nunca cambia |
| `codigo` | Código anónimo (`est-014`) que el sistema asigna. Único |
| `clave` | La contraseña **transformada**, no la contraseña en sí |
| `rol` | `estudiante` o `docente` |
| `grupo_id` | Enlace opcional a `grupos` |
| `activo` | Si es `falso`, la cuenta está bloqueada: no puede ingresar |
| `creado` | Fecha de registro |

**Decisiones:**

- **No hay nombre ni correo en esta tabla.** El correo vive en `identidades`. Así
  todo lo que analizas o exportas para SPSS usa el código anónimo y no revela
  quién es cada persona.
- **Bloquear no borra.** Una cuenta bloqueada conserva sus entregas y resultados,
  que son datos de investigación.
- **La clave no se guarda tal cual.** Se guarda transformada con un algoritmo
  llamado *scrypt* y un valor aleatorio propio de cada usuario (la "sal"). Ese
  proceso no se puede revertir. Al ingresar, el sistema transforma lo que
  escribes y compara el resultado. Por eso nadie, ni tú, puede ver las
  contraseñas; solo se pueden cambiar.
- **Hay un `id` y también un `codigo`.** Las demás tablas apuntan al `id`, que
  nunca cambia. Gracias a eso se pudo agregar la opción "cambiar código" sin
  perder el historial de nadie. Si apuntaran al código, cambiarlo rompería las
  relaciones.
- **`grupo_id` es opcional** porque los docentes no tienen grupo y un estudiante
  puede registrarse antes de asignarle uno.

**Relaciones:** un grupo tiene muchos usuarios. Un usuario tiene muchas sesiones,
muchas entregas y puede revisar muchas retroalimentaciones.

---

### identidades

**Para qué sirve:** guardar los datos personales de quien se registró por sí
mismo, **separados** de los datos de la investigación.

| Columna | Detalle |
|---|---|
| `usuario_id` | A qué cuenta pertenece. Único: una identidad por cuenta |
| `correo` | Se guarda en minúsculas. Único |
| `codigo_inscripcion_id` | Con qué código de inscripción se registró |
| `consentimiento_version` | Qué versión del texto de consentimiento aceptó |
| `consentimiento_fecha` | Cuándo lo aceptó |
| `creada` | Fecha de registro |

**Por qué es una tabla aparte y no una columna de `usuarios`:** es la decisión de
privacidad más importante del diseño. El estudiante ingresa con su correo, pero
el resto del sistema solo conoce su código anónimo. Un panel, una exportación o
una consulta sobre resultados nunca toca esta tabla. Para saber a quién
corresponde `est-014`, hay que consultar `identidades` a propósito, y solo el
docente lo ve.

**El consentimiento queda registrado:** versión y fecha. Si cambias el texto, se
guarda la versión nueva y sabes qué aceptó cada estudiante: es evidencia para tu
tesis.

**El correo no se verifica.** Cualquiera con un código de inscripción vigente
puede registrar el correo que escriba, aunque no sea suyo. Para este piloto el
código de inscripción es el control de acceso, y el docente puede bloquear
cuentas.

**Relación:** una cuenta tiene como máximo una identidad. Las cuentas que creó el
docente manualmente no tienen identidad.

---

### codigos_inscripcion

**Para qué sirve:** controlar quién puede registrarse. Es lo que permite que los
estudiantes se registren solos sin que el docente entregue una lista de datos.

| Columna | Detalle |
|---|---|
| `codigo` | Ocho caracteres con guion (`MPWX-7UYG`). Único |
| `grupo_id` | A qué grupo entra quien lo use |
| `activo` | Permite desactivarlo si se difunde |
| `vence` | Fecha límite opcional |
| `creado` | Fecha de creación |

**Decisiones:**

- **El código decide el grupo.** Así el docente asigna experimental o control por
  paralelo, sin que el estudiante elija.
- **Alfabeto sin caracteres confusos:** no usa `0`, `O`, `1`, `I` ni `L`, para
  que se pueda dictar o copiar sin errores.
- **Es difícil de adivinar:** son unos 850 000 millones de combinaciones y el
  sistema limita los intentos fallidos.
- **Se puede desactivar o hacer vencer.** Si un estudiante lo comparte fuera del
  curso, el docente lo corta sin afectar a los ya registrados.
- **Varios estudiantes usan el mismo código:** la relación es de uno a muchos
  entre el código y las identidades.

---

### sesiones

**Para qué sirve:** recordar quién ha ingresado, para no pedir la contraseña en
cada pantalla.

| Columna | Detalle |
|---|---|
| `huella` | Clave primaria. Es una huella (SHA-256) de la ficha de acceso |
| `usuario_id` | A quién pertenece |
| `vence` | Hasta cuándo es válida (12 horas) |

**Decisión:** al ingresar, el sistema entrega al navegador una ficha secreta.
En la base **no se guarda la ficha, sino su huella**. Si alguien leyera la
tabla, no podría usar esas huellas para entrar. Cuando el navegador presenta su
ficha, el sistema calcula la huella y la busca.

**Relación:** un usuario puede tener varias sesiones (por ejemplo, en el
computador y en el celular).

---

### practicas

**Para qué sirve:** guardar cada ejercicio que el docente crea.

| Columna | Detalle |
|---|---|
| `titulo`, `enunciado` | El texto del ejercicio |
| `formato_entrada`, `formato_salida` | Cómo se describen los datos que se leen y lo que se debe mostrar |
| `lenguaje` | Hoy solo C++ |
| `limite_segundos`, `limite_memoria_mb` | Límites de cada ejecución |
| `publicada` | Si es `falso`, es un borrador y los estudiantes no la ven |
| `creada` | Fecha de creación |

**Decisiones:**

- Los límites se guardan **por práctica** porque algunos ejercicios necesitan más
  tiempo que otros.
- Cuando una práctica ya tiene entregas, **no se pueden cambiar sus casos ni sus
  límites**, ni eliminarla. Si se pudiera, un resultado guardado como "falló por
  tiempo" podría dejar de tener sentido, y compararías entregas evaluadas con
  reglas distintas. Para cambiarlos se **duplica** la práctica.
- `formato_entrada` y `formato_salida` se agregaron después, porque los casos de
  prueba son solo ejemplos y el estudiante necesita la descripción general.

**Relaciones:** una práctica tiene uno o más casos y recibe muchas entregas.

---

### casos_prueba

**Para qué sirve:** guardar las pruebas con las que se califica cada práctica.

| Columna | Detalle |
|---|---|
| `practica_id` | A qué práctica pertenece |
| `nombre` | Por ejemplo, "vector vacío" |
| `entrada`, `salida` | Lo que se entrega al programa y lo que debe mostrar |
| `oculto` | Si es `verdadero`, el estudiante no ve sus datos |

**Por qué es una tabla aparte:** una práctica tiene **varios** casos, y una
columna solo puede guardar un valor. Cuando algo "tiene muchos", va en otra
tabla que apunta a su dueño. Esa es la forma de la relación uno a muchos.

**Los casos ocultos** existen para evitar que un estudiante escriba un programa
que solo imite los ejemplos. El sistema nunca envía los datos de un caso oculto
al estudiante ni a la IA.

**Relación:** cada caso pertenece a una práctica. La API exige que haya al menos
uno (`1..N`).

---

### entregas

**Para qué sirve:** guardar cada vez que un estudiante envía código.

| Columna | Detalle |
|---|---|
| `usuario_id`, `practica_id` | Quién la envió y a qué práctica |
| `lenguaje` | Con qué lenguaje se evaluó |
| `codigo` | El código tal como se envió |
| `intento` | Número de intento de ese estudiante en esa práctica: 1, 2, 3... |
| `estado` | `pendiente`, `en_proceso`, `evaluada`, `no_compila` o `error_sistema` |
| `enviada` | Fecha y hora del envío |

**Decisiones:**

- **Combinación única:** `(usuario_id, practica_id, intento)` no puede repetirse.
  Si un estudiante pulsara "Enviar" dos veces al mismo tiempo, la base impediría
  que ambas tomen el mismo número de intento.
- **Se conserva todo el historial**: una entrega nunca se sobrescribe. Así puedes
  medir si el estudiante corrigió sus errores en el intento siguiente (indicador
  2.2.1) y cuántos intentos necesita.
- **`enviada`** es el punto de partida del indicador de oportunidad: la
  diferencia entre esta fecha y la publicación de la retroalimentación.
- **`estado`** tiene un índice, que es como el índice de un libro: permite al
  trabajador encontrar rápido las entregas `pendiente` sin recorrer todas.
- `lenguaje` se guarda en la entrega porque cada entrega debe recordar con qué
  se evaluó, aunque en el futuro haya varios lenguajes.

**Relaciones:** pertenece a un usuario y a una práctica; tiene una o más
evaluaciones.

---

### evaluaciones

**Para qué sirve:** guardar lo que el sistema hizo con una entrega: compilarla y
ejecutarla.

| Columna | Detalle |
|---|---|
| `entrega_id` | Qué entrega se evaluó |
| `estado` | `evaluada`, `no_compila` o `error_sistema` |
| `mensajes_compilacion` | Lo que dijo el compilador |
| `fallo_sistema` | Si falló el sistema, el motivo |
| `casos_superados`, `casos_totales` | Cuántos casos pasó |
| `segundos` | Cuánto tardó |
| `iniciada`, `terminada` | Cuándo empezó y terminó |

**Por qué es distinta de la entrega:** la **entrega** es lo que el estudiante
hizo; la **evaluación** es lo que el sistema hizo con eso. Una entrega puede
evaluarse más de una vez, por ejemplo si Docker se cerró a la mitad y el docente
pide evaluarla de nuevo. Si ambas fueran la misma fila, se perdería el registro
del fallo, y no podrías calcular qué porcentaje de evaluaciones terminó sin
fallos del sistema (indicador 1.1.1).

**`fallo_sistema` y `mensajes_compilacion` son columnas distintas** porque
significan cosas distintas: un error de compilación es culpa del código del
estudiante; un fallo del sistema, no. Mezclarlos falsearía las estadísticas.

**Un dato repetido a propósito:** `casos_superados` y `casos_totales` se podrían
calcular contando filas de `resultados_caso`, pero se guardan también aquí para
que las listas y el panel sean rápidos. Es un equilibrio entre ahorrar espacio y
ahorrar tiempo.

**Relaciones:** una evaluación pertenece a una entrega y puede tener resultados
por caso, un análisis y una retroalimentación.

---

### resultados_caso

**Para qué sirve:** guardar qué pasó en **cada caso** de una evaluación.

| Columna | Detalle |
|---|---|
| `evaluacion_id` | A qué evaluación pertenece |
| `caso_id` | Qué caso se ejecutó |
| `veredicto` | `correcto`, `salida_incorrecta`, `tiempo_agotado`... |
| `salida_obtenida`, `errores` | Lo que produjo el programa |
| `segundos` | Cuánto tardó ese caso |

**Es una tabla intermedia.** Hay una relación de "muchos a muchos":
una evaluación recorre varios casos, y un caso aparece en muchas evaluaciones
(la de cada estudiante). Las bases de datos no pueden representar eso con una
sola columna. La solución es una tabla en medio, con una fila por cada pareja
(evaluación, caso) y dos claves foráneas que apuntan a cada lado.

**Por qué importa:** de aquí sale el indicador 2.2.2 (errores recurrentes) y el
panel de "resultados con error más frecuentes".

**Por eso no se cambian los casos de una práctica con entregas:** estas filas
apuntan a los casos. Cambiar un caso alteraría el significado de resultados ya
guardados.

---

### analisis

**Para qué sirve:** guardar las medidas de calidad del código (análisis estático).

| Columna | Detalle |
|---|---|
| `evaluacion_id` | Único: una evaluación tiene como máximo un análisis |
| `estado` | `completo` o `fallo` |
| `herramientas` | Nombre y versión de las herramientas usadas |
| `total_alertas`, `lineas_codigo`, `total_funciones` | Conteos |
| `complejidad_maxima`, `complejidad_promedio`, `duplicacion` | Medidas de calidad |
| `funciones` | Lista con la complejidad de cada función |
| `fallo`, `segundos`, `creado` | Seguimiento |

**Por qué es una tabla aparte y no columnas de `evaluaciones`:**

- Solo existe si el código **compiló**. Las evaluaciones sin análisis habrían
  llenado `evaluaciones` de columnas vacías.
- Puede **fallar de forma independiente**: el código se evaluó bien, pero el
  análisis no. Así se registra el fallo sin perder la evaluación.
- Es una relación **uno a uno**: la columna única en `evaluacion_id` impide que
  una evaluación tenga dos análisis.

**Decisiones:**

- Si el análisis falló, las medidas quedan **vacías (nulas), no en cero**. Un
  cero significaría "no encontró alertas", y es muy distinto de "no se pudo
  analizar". Esto evita sesgar los promedios.
- `herramientas` guarda las versiones (Cppcheck y Lizard) para que, en tu
  informe, puedas decir con qué se midió y que fue lo mismo para todos.
- `funciones` es una lista de largo variable (una por función del programa) que
  solo se muestra, nunca se busca ni se suma. Por eso se guarda como **JSON**,
  un formato de texto estructurado, en vez de crear otra tabla.

---

### hallazgos

**Para qué sirve:** guardar cada alerta individual del análisis.

| Columna | Detalle |
|---|---|
| `analisis_id` | A qué análisis pertenece |
| `linea`, `columna` | Dónde está |
| `severidad` | `error`, `style`, `performance`... |
| `regla` | Identificador de la regla, por ejemplo `unusedVariable` |
| `mensaje` | Descripción original de la herramienta |

**Por qué cada alerta es una fila:** un análisis tiene **muchas** alertas, y al
guardarlas por separado se puede **contar y agrupar**: "¿cuántos estudiantes
tienen variables sin usar?". Eso no se podría hacer si todas estuvieran juntas en
un texto. De aquí salen las alertas más frecuentes de los paneles.

`regla` tiene un índice, que acelera esa agrupación cuando haya miles de filas.

---

### retroalimentaciones

**Para qué sirve:** guardar el borrador de la IA, la revisión del docente y su
publicación.

| Columna | Detalle |
|---|---|
| `evaluacion_id` | Único: una por evaluación |
| `estado` | `pendiente`, `generando`, `borrador`, `fallo` o `publicada` |
| `informe_ia` | La respuesta original de la IA, **intacta** |
| `resumen`, `fortalezas` | El texto final, editable por el docente |
| `modelo`, `version_instrucciones` | Qué modelo y qué instrucciones se usaron |
| `tokens_entrada`, `tokens_salida` | Cuánto se gastó |
| `creada`, `intentada`, `publicada` | Las tres fechas del proceso |
| `revisor_id` | Qué docente la revisó |
| `fallo` | Si la IA falló, el motivo |

**Decisiones:**

- **Se conserva el original de la IA** en `informe_ia` aunque el docente cambie el
  texto. Así puedes medir cuánto corrige el docente, y la comparación sigue siendo
  válida.
- **Los estados forman un recorrido:** `pendiente` (en cola) → `generando` →
  `borrador` (lista para revisar) → `publicada`. Si algo sale mal, `fallo`. El
  estudiante solo ve las `publicada`.
- **`modelo`, `version_instrucciones` y los tokens** sirven para
  **reproducibilidad y costo**. Cuando alguien te pregunte con qué modelo se
  generó o cuánto costó, está registrado. También permite descubrir si la API usó
  un modelo de respaldo.
- **Las tres fechas:** `creada` (se pidió), `intentada` (se llamó a la IA) y
  `publicada` (la vio el estudiante). **`publicada` menos `enviada`** de la entrega
  es tu indicador 2.1.1, el tiempo hasta la retroalimentación.
- **`revisor_id` es opcional**, porque mientras nadie la revisa no hay revisor.
  Apunta a `usuarios`.
- **Una por evaluación** (único), y no existe si el estudiante es del grupo de
  control.
- Lo **publicado no se modifica**: es una regla del sistema, para que lo que el
  estudiante vio quede como evidencia.

---

### observaciones

**Para qué sirve:** guardar cada observación individual de la retroalimentación.

| Columna | Detalle |
|---|---|
| `retroalimentacion_id` | A cuál pertenece |
| `origen` | `ia` o `docente` |
| `tipo`, `linea` | Categoría y línea del código |
| `explicacion`, `sugerencia` | El texto final |
| `explicacion_ia`, `sugerencia_ia` | Lo que propuso la IA, sin cambios |
| `valoracion` | `correcta` o `incorrecta`, según el docente |

**Por qué cada observación es una fila:** el docente juzga **cada una por
separado**. Eso permite calcular el indicador 1.3.1: *porcentaje de observaciones
correctas según el docente*. Si fueran un solo texto, solo podrías saber si la
retroalimentación completa era buena o mala.

**Por qué hay dos pares de textos (`explicacion` y `explicacion_ia`):** el primero
es el que ve el estudiante, que el docente puede haber corregido; el segundo es
la copia fija de lo que dijo la IA. Comparándolos mides **cuánto edita** el
docente.

**`origen`** distingue las observaciones que la IA propuso de las que el docente
agregó. A estas últimas no se les aplica `valoracion`, porque nadie evalúa su
propio aporte, y por eso las columnas `_ia` quedan vacías.

## 4. Resumen de las relaciones y por qué son así

| Relación | Por qué esa forma |
|---|---|
| grupo → usuarios (1 a N) | Muchos estudiantes comparten un grupo; cada uno está en uno solo |
| grupo → códigos de inscripción (1 a N) | Un paralelo puede tener varios códigos, por ejemplo uno que venció |
| usuario → identidad (1 a 0..1) | El correo queda separado de los datos de investigación |
| código de inscripción → identidades (1 a N) | Muchos estudiantes se registran con el mismo código |
| usuario → sesiones (1 a N) | Puede ingresar desde varios dispositivos |
| usuario → entregas (1 a N) | Envía muchas, y se conservan todas |
| práctica → casos (1 a N, al menos 1) | Una práctica no se puede evaluar sin casos |
| práctica → entregas (1 a N) | Muchos estudiantes la resuelven |
| entrega → evaluaciones (1 a N) | Puede reevaluarse tras un fallo del sistema |
| evaluación → resultados_caso (1 a N) | Un resultado por caso ejecutado |
| caso ↔ evaluación (N a N, por resultados_caso) | Cada caso se mide en muchas evaluaciones |
| evaluación → análisis (1 a 0..1) | Solo si compiló; como máximo uno |
| análisis → hallazgos (1 a N) | Una fila por alerta, para poder contarlas |
| evaluación → retroalimentación (1 a 0..1) | No existe para el grupo de control |
| retroalimentación → observaciones (1 a N) | Cada una se valora por separado |
| usuario → retroalimentación (0..1 a N) | El docente que la revisó |

## 5. Decisiones que se repiten en todo el diseño

- **Números internos como identificadores.** Cada tabla tiene un `id` que nunca
  cambia. Los datos "visibles" (como el código del estudiante) pueden cambiar sin
  romper las relaciones.
- **Nada se sobrescribe.** Las entregas, evaluaciones y retroalimentaciones se
  acumulan. Para una investigación, el historial es el dato.
- **Los vacíos significan "no se sabe", no cero.** Por eso varias columnas
  permiten valores nulos.
- **Se separa lo que puede fallar por separado.** Evaluación, análisis e IA son
  tablas distintas; que una falle no destruye a las otras.
- **Se guarda lo necesario para reproducir los resultados:** versión de las
  herramientas, modelo de IA y versión de las instrucciones.
- **Las fechas se guardan con zona horaria**, en hora universal (UTC). La página las
  muestra en la hora del navegador y el panel del docente filtra por días en hora
  de Bolivia.
- **Los datos personales están aislados.** El correo vive en `identidades`,
  separado de todo lo que se analiza. No hay nombre, contraseña en claro ni ficha
  de sesión guardados.
- **Las reglas importantes las impone la base de datos**, no solo la pantalla:
  códigos únicos, intentos únicos y una retroalimentación por evaluación.

## 6. Limitaciones que debes conocer

- **El grupo del estudiante es el actual, no el de cada fecha.** `entregas` no
  guarda a qué grupo pertenecía el estudiante al enviar. Si cambias a alguien de
  grupo, **todo su historial pasa al grupo nuevo**. Para la validación, asigna los
  grupos al inicio y no los cambies. Si necesitas permitirlo, hay que agregar el
  grupo a cada entrega.
- **`casos_superados` está duplicado** en `evaluaciones` y en `resultados_caso`. Si
  alguien corrigiera datos a mano en una tabla, podrían quedar distintos.
- **Una práctica sola tiene un lenguaje.** Cuando se agreguen Pascal, Java,
  Python y C#, habrá que decidir si el lenguaje se elige en la práctica o en la
  entrega.
- **Las columnas nuevas se agregan con una función propia** (`migraciones.py`),
  no con una herramienta profesional de migraciones. Es suficiente para el
  prototipo, pero cambios grandes pedirán algo más robusto.
