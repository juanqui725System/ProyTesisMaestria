<script setup lang="ts">
defineProps<{
  titulo: string
  /** Nulo cuando todavía no hay datos. */
  valor: string | number | null
  detalle?: string
}>()
</script>

<template>
  <div class="indicador">
    <dt>{{ titulo }}</dt>
    <dd class="valor">{{ valor ?? '—' }}</dd>
    <dd class="nota">{{ valor === null ? 'Sin datos todavía' : detalle }}</dd>
  </div>
</template>
