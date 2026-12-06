# Metodología: diseño y conformación de los grupos de estudio

Borrador para el capítulo 2 (Diseño metodológico). Lo que está entre [corchetes]
es una decisión o un dato que debes completar o confirmar con tu director. Ajusta
la numeración a la de tu documento.

## 2.x. Diseño y conformación de los grupos de estudio

### 2.x.1. Diseño de la validación

La validación del modelo sigue un diseño cuasi-experimental con grupo de control no
equivalente y mediciones antes y después de la intervención (prueba inicial y
prueba final). Se eligió este diseño porque los estudiantes de Programación I se
inscriben en paralelos ya constituidos y no es posible asignarlos individualmente
al azar. Este tipo de diseño permite estimar el efecto de una intervención en
contextos educativos reales, siempre que se controlen las amenazas a su validez
interna (Campbell y Stanley, 1966; Shadish et al., 2002).

La variable independiente es el modelo de evaluación automatizada con inteligencia
artificial, y la variable dependiente es la retroalimentación de las prácticas de
programación, operacionalizada en el Cuadro No. 1.

### 2.x.2. Grupos y condiciones

Se conforman dos grupos, cada uno a partir de uno o más paralelos de Programación
I:

- **Grupo experimental.** Trabaja con el modelo completo: evaluación automática con
  casos de prueba, análisis estático del código y retroalimentación formativa
  redactada con un modelo de lenguaje y validada por el docente antes de llegar al
  estudiante.
- **Grupo de control.** [Opción A: continúa con la forma habitual de revisión y
  retroalimentación de la materia, sin utilizar la plataforma.] [Opción B: utiliza
  la plataforma con evaluación automática y análisis del código, pero sin
  retroalimentación generada con inteligencia artificial.]

Cuadro No. 2. Condiciones de los grupos

| Componente | Grupo experimental | Grupo de control |
|---|---|---|
| Prácticas y casos de prueba | Las mismas | Las mismas |
| Docente | [Mismo docente / docentes distintos] | [Mismo docente / docentes distintos] |
| Evaluación automática | Sí | [Sí / No] |
| Análisis estático del código | Sí | [Sí / No] |
| Retroalimentación con IA validada por el docente | Sí | No |
| Prueba inicial y prueba final | Sí | Sí |

Fuente: Elaboración propia, 2026

Con la opción A, la comparación estima el efecto del modelo completo frente a la
práctica habitual. Con la opción B, estima el efecto específico de la
retroalimentación con inteligencia artificial. La elección debe ser coherente con
la hipótesis y con el objetivo general de la investigación.

### 2.x.3. Asignación de los paralelos

La unidad de asignación es el paralelo, no el estudiante. [Describir el criterio:
por ejemplo, sorteo entre los paralelos disponibles, o la decisión de la jefatura
de carrera por razones de horario.] Una vez asignado, el grupo de cada estudiante
no se modifica durante la validación, para evitar que su historial se atribuya a
otra condición.

Tamaño previsto: grupo experimental n = [__] y grupo de control n = [__].

### 2.x.4. Equivalencia inicial

Como los grupos no se forman al azar, pueden diferir antes de la intervención. Para
verificarlo, ambos grupos rinden la misma prueba inicial, se comparan sus resultados
y se describen sus características [por ejemplo, turno, experiencia previa en
programación]. Si existen diferencias, se tienen en cuenta en el análisis de los
resultados.

### 2.x.5. Implementación en el prototipo

La plataforma aplica la condición de cada grupo de forma automática:

1. El docente crea los grupos e indica su tipo (experimental o de control).
2. Para cada paralelo, el docente genera un código de inscripción vinculado a su
   grupo y lo comunica en clase.
3. Los estudiantes se registran con su correo electrónico y ese código, y aceptan el
   consentimiento informado. El sistema les asigna un código anónimo.
4. El tipo de grupo determina si se genera retroalimentación con inteligencia
   artificial: solo los estudiantes del grupo experimental la reciben.
5. El sistema registra de cada entrega el grupo, el número de intento, los resultados,
   las alertas del análisis, las fechas y el contenido de la retroalimentación, y
   no permite cambiar el tipo de un grupo cuando ya existen entregas.

### 2.x.6. Control de amenazas a la validez

Cuadro No. 3. Amenazas a la validez y medidas de control

| Amenaza | Medida |
|---|---|
| Maduración e historia (los estudiantes mejoran con el tiempo y por la materia) | Grupo de control con el mismo periodo, contenidos y prácticas |
| Selección (grupos no equivalentes) | Prueba inicial y comparación de las diferencias entre la prueba inicial y la final |
| Contaminación entre grupos (compartir retroalimentación o respuestas) | Acceso con código de inscripción por paralelo, indicación a los estudiantes de no compartirla y revisión de su cumplimiento [definir] |
| Diferencias entre docentes | [Mismo docente en ambos grupos / registro del docente y análisis de su efecto] |
| Instrumentación (cambios en cómo se mide) | Misma prueba, rúbrica y casos de prueba para ambos grupos; instrumentos validados por juicio de expertos |
| Abandono | Registro de las bajas por grupo y descripción de quienes completan la validación |
| Efecto de novedad | Duración suficiente de la intervención y análisis por práctica |

Fuente: Elaboración propia, 2026

### 2.x.7. Consideraciones éticas

La participación es voluntaria y requiere consentimiento informado, que el
estudiante acepta al registrarse y que se conserva con su versión y fecha. Los
resultados de la plataforma no sustituyen la calificación del docente. En el
análisis se utiliza un código anónimo: el correo electrónico se almacena por
separado de los datos de investigación y no se incluye en las bases que se
analizan. El código de los estudiantes, sin sus datos personales, se procesa con un
servicio externo de inteligencia artificial, lo cual se informa en el
consentimiento. Para no desfavorecer al grupo de control, [al concluir la
validación se le ofrecerá acceso al modelo y a la retroalimentación].

### 2.x.8. Análisis de la comparación entre grupos

Se compararán los grupos mediante la diferencia entre la prueba final y la inicial de
cada estudiante, con la prueba t de Student o la U de Mann-Whitney según el
resultado de la prueba de normalidad, como se describe en la sección 2.9.

## Referencias sugeridas

Campbell, D. T., y Stanley, J. C. (1966). *Experimental and quasi-experimental designs
for research*. Rand McNally.

Shadish, W. R., Cook, T. D., y Campbell, D. T. (2002). *Experimental and
quasi-experimental designs for generalized causal inference*. Houghton Mifflin.

Verifica los datos de las citas y ajusta el formato a las normas que exige tu
facultad.
