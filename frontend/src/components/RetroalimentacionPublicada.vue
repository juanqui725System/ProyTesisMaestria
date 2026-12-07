<script setup lang="ts">
import type { Retroalimentacion } from "../types";
import { TIPOS_OBSERVACION, fecha } from "../utils/textos";

defineProps<{ retro: Retroalimentacion }>();
</script>

<template>
  <section class="retro">
    <h3>Retroalimentación</h3>

    <p v-if="retro.estado !== 'publicada'" class="aviso">
      Tu docente la está revisando. Aparecerá aquí cuando la publique.
    </p>

    <template v-else>
      <p class="texto">{{ retro.resumen }}</p>
      <template v-if="retro.fortalezas">
        <h4>Lo que hiciste bien</h4>
        <p class="texto">{{ retro.fortalezas }}</p>
      </template>

      <ul v-if="retro.observaciones?.length" class="hallazgos">
        <li v-for="(observacion, i) in retro.observaciones" :key="i">
          <strong>
            {{ TIPOS_OBSERVACION[observacion.tipo] ?? observacion.tipo }}
            <template v-if="observacion.linea">
              · línea {{ observacion.linea }}
            </template>
          </strong>
          <span class="texto">{{ observacion.explicacion }}</span>
          <span v-if="observacion.sugerencia" class="texto">
            <em>Para avanzar:</em> {{ observacion.sugerencia }}
          </span>
        </li>
      </ul>

      <p v-if="retro.publicada" class="nota">
        Publicada el {{ fecha(retro.publicada) }} tras la revisión de tu docente.
        Se redactó con ayuda de inteligencia artificial.
      </p>
    </template>
  </section>
</template>
