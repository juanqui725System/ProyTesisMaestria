# Exportación de datos

Desde **Panel → Exportar datos** el docente descarga dos archivos CSV del curso
actual. Son anónimos: usan el código del estudiante (`est-014`) y no contienen
nombres, apellidos, apodo ni correo. Un docente que dicta solo algunos
paralelos exporta únicamente los suyos.

**Formato:** UTF-8 con marca de orden de bytes (Excel lee bien los acentos),
separador coma, decimales con punto. **Campo vacío = sin dato**, no cero (por
ejemplo, un código que no compiló no tiene alertas medidas).

**En SPSS:** Archivo → Importar datos → Datos de texto, delimitador coma,
decimal punto, primera fila con nombres de variables. `condicion_cod` ya viene
codificada (1 experimental, 0 control).

## entregas-N.csv — una fila por entrega

| Variable | Significado | Indicador |
|---|---|---|
| estudiante | Código anónimo | |
| paralelo, condicion, condicion_cod | Paralelo actual del estudiante en el curso y su condición (experimental = 1, control = 0) | Diseño |
| practica_id, practica, lenguaje | Práctica y lenguaje de la entrega (cpp, python, java, csharp, pascal) | |
| intento | Número de intento del estudiante en esa práctica | 2.2 |
| enviada | Fecha y hora de envío (hora de Bolivia) | 2.1.1 |
| estado_entrega | pendiente, en_proceso, evaluada, no_compila o error_sistema | |
| compila | 1 compiló, 0 no compiló; vacío si aún no se evaluó | |
| casos_superados, casos_totales, porcentaje_casos | Resultado de la última evaluación válida | 1.1.2 |
| segundos_evaluacion | Duración de esa evaluación | |
| ejecuciones, fallos_sistema | Veces que se ejecutó el evaluador y cuántas fallaron por el sistema | 1.1.1 |
| alertas, lineas_codigo, complejidad_maxima, duplicacion_porcentaje | Análisis estático; vacío si no compiló, el análisis falló o el lenguaje no mide alertas (Java, C#, Pascal) | 1.2.1, 1.2.2 |
| retro_estado | pendiente, generando, borrador, fallo o publicada; vacío si no corresponde (grupo de control) | |
| retro_modelo, tokens_entrada, tokens_salida | Modelo que redactó la retroalimentación y su consumo | |
| obs_ia, obs_ia_correctas, obs_ia_incorrectas, obs_ia_sin_valorar | Observaciones de la IA y su valoración por el docente | 1.3.1 |
| obs_docente | Observaciones agregadas por el docente | |
| horas_hasta_publicacion | Horas entre el envío y la publicación al estudiante | 2.1.1 |
| nota_sistema | Nota de 0 a 100 calculada con la rúbrica del sistema; vacía si no hay resultado | 1.3.2 |
| nota_docente | Nota de 0 a 100 que puso el docente; vacía si no calificó esa entrega | 1.3.2 |
| nota_version | Versión de la rúbrica con que se calculó `nota_sistema` | 1.3.2 |

La «última evaluación válida» es la última cuyo estado es evaluada o no_compila;
las fallas del sistema no cuentan como resultado.

## estudiantes-N.csv — una fila por estudiante

Incluye a quienes no han entregado.

| Variable | Significado |
|---|---|
| estudiante, paralelo, condicion, condicion_cod | Igual que arriba |
| matricula_activa | 1 en el curso, 0 retirado |
| entregas | Total de entregas |
| practicas_intentadas, practicas_resueltas | Prácticas con al menos una entrega evaluada / con todos los casos superados en su última entrega |
| intentos_promedio | Entregas por práctica intentada |
| porcentaje_casos_promedio | Promedio, por práctica, del porcentaje de casos de su última entrega evaluada |
| alertas_promedio | Promedio de alertas de sus entregas analizadas |
| retro_publicadas | Retroalimentaciones que recibió |
| obs_ia_correctas, obs_ia_incorrectas | Valoración de las observaciones de la IA que recibió |

## Concordancia (indicador 1.3.2)

Usa solo las filas con `nota_sistema` y `nota_docente` presentes. Para el **CCI**
(coeficiente de correlación intraclase) usa las dos notas tal cual: Analizar →
Escala → Análisis de fiabilidad → Estadísticos → Coeficiente de correlación
intraclase. Para el **kappa ponderado** hay que pasar cada nota a categorías con
los mismos cortes en ambas (por ejemplo 0–59, 60–79, 80–100); el kappa
ponderado se calcula en SPSS o R, no viene precalculado. Define los cortes y el
tipo de ponderación antes de ver los datos.

## Precauciones

- Antes de analizar, descarta las entregas de prueba y las cuentas del docente
  (no se exportan, pero sí las cuentas de estudiante creadas para probar).
- El paralelo es el actual: si un estudiante cambió de paralelo, todas sus
  entregas figuran en el nuevo.
- Los archivos no se pueden cambiar después de descargados; vuelve a exportar
  para tener los datos al día y guarda la fecha de la descarga.
