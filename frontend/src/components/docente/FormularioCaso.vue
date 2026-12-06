<script setup lang="ts">
import type { DatosPractica } from '../../types'

defineProps<{ numero: number; bloqueado: boolean; unico: boolean }>()
defineEmits<{ quitar: [] }>()
const caso = defineModel<DatosPractica['casos'][number]>({ required: true })
</script>

<template>
  <fieldset :disabled="bloqueado">
    <legend>Caso {{ numero }}</legend>
    <label>
      Nombre
      <input v-model="caso.nombre" required maxlength="100" />
    </label>
    <div class="pareja">
      <label>
        Entrada
        <textarea v-model="caso.entrada" rows="4" maxlength="65536" spellcheck="false" />
      </label>
      <label>
        Salida esperada
        <textarea v-model="caso.salida" rows="4" maxlength="65536" spellcheck="false" />
      </label>
    </div>
    <div class="acciones">
      <label class="casilla">
        <input v-model="caso.oculto" type="checkbox" />
        Oculto para el estudiante
      </label>
      <button type="button" class="secundario" :disabled="unico" @click="$emit('quitar')">
        Quitar caso
      </button>
    </div>
  </fieldset>
</template>
