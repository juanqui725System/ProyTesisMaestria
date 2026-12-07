<script setup lang="ts">
import type { Analisis } from "../types";
import { REGLAS, SEVERIDADES } from "../utils/textos";

defineProps<{ analisis: Analisis; docente?: boolean }>();
</script>

<template>
  <div>
    <h3>Análisis del código</h3>

    <template v-if="analisis.estado === 'fallo'">
      <p class="aviso">No se pudo analizar la calidad del código.</p>
      <pre v-if="docente">{{ analisis.fallo }}</pre>
    </template>

    <template v-else>
      <dl class="medidas">
        <div>
          <dt>Alertas</dt>
          <dd>{{ analisis.total_alertas ?? "—" }}</dd>
        </div>
        <div>
          <dt>Complejidad máxima</dt>
          <dd>{{ analisis.complejidad_maxima }}</dd>
        </div>
        <div>
          <dt>Código repetido</dt>
          <dd>{{ analisis.duplicacion }} %</dd>
        </div>
        <div>
          <dt>Líneas de código</dt>
          <dd>{{ analisis.lineas_codigo }}</dd>
        </div>
      </dl>

      <p v-if="analisis.total_alertas === null" class="nota">
        Para este lenguaje no hay alertas automáticas: solo se miden la
        complejidad, el código repetido y el tamaño.
      </p>
      <p v-else-if="!analisis.total_alertas" class="nota">
        La herramienta no encontró alertas. Eso no garantiza que el código sea
        correcto.
      </p>
      <ul v-else class="hallazgos">
        <li
          v-for="(hallazgo, i) in analisis.hallazgos"
          :key="i"
          :class="{ grave: hallazgo.severidad === 'error' }"
        >
          <strong>
            Línea {{ hallazgo.linea }} ·
            {{ SEVERIDADES[hallazgo.severidad] ?? hallazgo.severidad }}
          </strong>
          <span v-if="REGLAS[hallazgo.regla]">{{
            REGLAS[hallazgo.regla]
          }}</span>
          <span class="nota" lang="en">{{ hallazgo.mensaje }}</span>
        </li>
      </ul>
      <p
        v-if="analisis.total_alertas! > analisis.hallazgos.length"
        class="nota"
      >
        Se muestran las primeras {{ analisis.hallazgos.length }} alertas.
      </p>

      <details v-if="analisis.funciones.length">
        <summary>Complejidad por función</summary>
        <p class="nota">
          La complejidad ciclomática cuenta los caminos posibles: sube con cada
          condición o ciclo.
        </p>
        <div class="tabla">
          <table>
            <thead>
              <tr>
                <th>Función</th>
                <th>Línea</th>
                <th>Complejidad</th>
                <th>Líneas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(funcion, i) in analisis.funciones" :key="i">
                <td>{{ funcion.nombre }}</td>
                <td>{{ funcion.linea }}</td>
                <td>{{ funcion.complejidad }}</td>
                <td>{{ funcion.lineas }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </details>
      <p v-if="docente" class="nota">{{ analisis.herramientas }}</p>
    </template>
  </div>
</template>
