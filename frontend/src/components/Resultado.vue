<script setup lang="ts">
import type { Entrega } from '../types'
import { VEREDICTOS } from '../utils/textos'
import AnalisisEstatico from './AnalisisEstatico.vue'
import RetroalimentacionPublicada from './RetroalimentacionPublicada.vue'

defineProps<{ entrega: Entrega; docente?: boolean }>()
</script>

<template>
  <section class="tarjeta" aria-live="polite">
    <h2>Resultado del intento {{ entrega.intento }}</h2>

    <p v-if="entrega.estado === 'pendiente'">En espera de evaluación…</p>
    <p v-else-if="entrega.estado === 'en_proceso'">
      {{ docente ? 'Evaluando…' : 'Evaluando tu código…' }}
    </p>
    <template v-else-if="entrega.estado === 'error_sistema'">
      <p class="aviso">
        El sistema no pudo evaluar esta entrega.
        <template v-if="!docente">No es un error de tu código: avisa a tu docente.</template>
      </p>
      <pre v-if="docente">{{ entrega.evaluacion?.fallo_sistema }}</pre>
    </template>

    <template v-else-if="entrega.evaluacion">
      <p v-if="entrega.estado === 'no_compila'" class="error">
        {{ docente ? 'El código no compila.' : 'Tu código no compila.' }}
      </p>
      <p v-else class="total">
        {{ entrega.evaluacion.casos_superados }} de
        {{ entrega.evaluacion.casos_totales }} casos superados
      </p>
      <p v-if="docente" class="nota">
        Tiempo de evaluación: {{ entrega.evaluacion.segundos }} s
      </p>

      <!-- El docente la revisa en su propio panel. -->
      <RetroalimentacionPublicada
        v-if="!docente && entrega.evaluacion.retroalimentacion"
        :retro="entrega.evaluacion.retroalimentacion" />

      <template v-if="entrega.evaluacion.mensajes_compilacion">
        <h3>Mensajes del compilador</h3>
        <pre>{{ entrega.evaluacion.mensajes_compilacion }}</pre>
      </template>

      <ul class="casos">
        <li v-for="(caso, i) in entrega.evaluacion.casos" :key="i">
          <details :class="caso.veredicto === 'correcto' ? 'bien' : 'mal'">
            <summary>
              <span aria-hidden="true">{{ caso.veredicto === 'correcto' ? '✓' : '✗' }}</span>
              {{ caso.nombre }}: {{ VEREDICTOS[caso.veredicto] ?? caso.veredicto }}
              <span v-if="docente && caso.oculto">(oculto)</span>
            </summary>
            <p v-if="caso.oculto && !docente">Caso oculto: no se muestran sus datos.</p>
            <template v-else>
              <h4>Entrada</h4>
              <pre>{{ caso.entrada }}</pre>
              <h4>Salida esperada</h4>
              <pre>{{ caso.salida_esperada }}</pre>
              <h4>{{ docente ? 'Salida obtenida' : 'Tu salida' }}</h4>
              <pre>{{ caso.salida_obtenida || '(sin salida)' }}</pre>
              <template v-if="caso.errores">
                <h4>Errores</h4>
                <pre>{{ caso.errores }}</pre>
              </template>
            </template>
          </details>
        </li>
      </ul>

      <AnalisisEstatico v-if="entrega.evaluacion.analisis"
                        :analisis="entrega.evaluacion.analisis" :docente="docente" />
    </template>
  </section>
</template>
