# Modelo entidad-relación

Base de datos PostgreSQL con 18 tablas. Se generó a partir de las definiciones
en `backend/api/modelos.py`. Si cambias ese archivo, actualiza `modelo-er.mmd` y
vuelve a generar la imagen.

Archivos: `modelo-er.png` (imagen), `modelo-er.svg` (vectorial, para Word) y
`modelo-er.mmd` (texto editable en https://mermaid.live).

![Modelo entidad-relación](modelo-er.png)

## Relaciones

| Tabla padre | Cardinalidad | Tabla hija | Significado |
|---|---|---|---|
| cursos | 1 a 0..N | grupos | Un curso tiene varios paralelos |
| cursos | 1 a 0..N | practicas | Las prácticas pertenecen a un curso |
| cursos | N a M | usuarios (docentes) | Quiénes dictan cada curso, mediante curso_docentes |
| grupos | N a M | usuarios (docentes) | Qué paralelos dicta cada docente, mediante grupo_docentes |
| grupos | 1 a 0..N | matriculas | Los estudiantes de un paralelo |
| usuarios | 1 a 0..N | matriculas | Un estudiante puede estar en varios cursos |
| grupos | 1 a 0..N | codigos_inscripcion | Cada código de inscripción lleva a un paralelo |
| codigos_inscripcion | 0..1 a 0..N | matriculas | Con qué código entró cada estudiante |
| usuarios | 1 a 0..1 | identidades | Datos personales; las cuentas creadas por el docente no los tienen |
| usuarios | 1 a 0..N | sesiones | Sesiones de acceso abiertas |
| usuarios | 1 a 0..N | entregas | Un estudiante envía varias entregas |
| usuarios | 0..1 a 0..N | retroalimentaciones | El docente que la revisó |
| practicas | 1 a 1..N | casos_prueba | Toda práctica tiene al menos un caso |
| practicas | 1 a 0..N | entregas | Una práctica recibe varias entregas |
| entregas | 1 a 0..N | evaluaciones | Más de una si se reevalúa tras un fallo del sistema |
| evaluaciones | 1 a 0..N | resultados_caso | Un resultado por cada caso ejecutado |
| casos_prueba | 1 a 0..N | resultados_caso | El caso que se midió |
| evaluaciones | 1 a 0..1 | analisis | Solo si el código compiló |
| analisis | 1 a 0..N | hallazgos | Alertas del análisis estático |
| evaluaciones | 1 a 0..1 | retroalimentaciones | No la reciben el grupo de control ni las entregas que no se evaluaron |
| retroalimentaciones | 1 a 0..N | observaciones | Observaciones de la IA y del docente |

## Tablas

| Tabla | Qué guarda | Indicador que respalda |
|---|---|---|
| grupos | Grupos experimental y de control | Diseño cuasi-experimental |
| cursos | Materia y gestión, si está archivado y si se muestran nombres al revisar | Reutilización del sistema |
| curso_docentes | Qué docentes dictan cada curso y si dictan todos sus paralelos | Varios docentes |
| grupo_docentes | Qué paralelos dicta un docente que no dicta todos los del curso | Varios docentes |
| grupos | Paralelo de un curso. Su tipo (experimental o control) es la condición del estudio | Diseño cuasi-experimental |
| usuarios | Código anónimo, clave protegida, rol, si es administrador y si está activa. Sin datos personales | Todos los análisis por estudiante |
| matriculas | En qué paralelo está cada estudiante y si fue retirado | Estudiantes en varios cursos |
| identidades | Nombres, apellidos, apodo, correo y consentimiento. Separada de los datos de investigación; no se exporta | Ética y protección de datos |
| codigos_inscripcion | Código por paralelo, con vencimiento y estado | Control de quién participa |
| sesiones | Huella de la ficha de acceso y vencimiento | Seguridad |
| practicas | Enunciado, descripción de entrada y salida, límites y publicación | |
| casos_prueba | Entrada, salida esperada y si es oculto | 1.1.2 |
| entregas | Código enviado, intento, estado, fecha de envío y la nota del docente (con quién y cuándo la puso) | 2.1.1, 2.2, 1.3.2 |
| evaluaciones | Ejecución del evaluador: estado, casos superados, tiempo y fallo del sistema | 1.1.1, 1.1.2, 1.4.1 |
| resultados_caso | Veredicto, salida y tiempo de cada caso | 2.2.2 |
| analisis | Medidas del código: alertas, complejidad y duplicación | 1.2.1, 1.2.2 |
| hallazgos | Cada alerta, con regla, línea y mensaje | 1.2.1, 2.2.2 |
| retroalimentaciones | Informe original de la IA, modelo, tokens, texto final y fecha de publicación | 1.3.1, 2.1.1 |
| observaciones | Cada observación, su valoración y el texto original de la IA | 1.3.1 |

## Restricciones

- **Únicos:** `cursos(nombre, gestion)`, `grupos(curso_id, nombre)`, `matriculas(usuario_id, grupo_id)`, `usuarios.codigo`, `identidades.correo`,
  `identidades.usuario_id`, `codigos_inscripcion.codigo`,
  `analisis.evaluacion_id` y `retroalimentaciones.evaluacion_id`.
- **Único compuesto:** `entregas(usuario_id, practica_id, intento)`, que impide
  repetir un número de intento.
- **Opcionales:** `usuarios.grupo_id`, `retroalimentaciones.revisor_id` y las
  medidas de `analisis`. Quedan vacías si el análisis falló, no en cero.
- **Borrado:** una práctica con entregas no se puede eliminar, para no perder
  datos de investigación.
- **Datos originales:** `retroalimentaciones.informe_ia` y las columnas
  `explicacion_ia` y `sugerencia_ia` conservan lo que propuso la IA, aunque el
  docente edite el texto.

## Para la tesis

Puedes incluirlo como figura:

> **Figura N.** Modelo entidad-relación de la base de datos del prototipo
> **Fuente:** Elaboración propia, 2026
