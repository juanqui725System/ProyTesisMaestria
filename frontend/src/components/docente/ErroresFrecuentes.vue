<script setup lang="ts">
import type { ErrorFrecuente } from '../../types'

defineProps<{
  titulo: string
  errores: ErrorFrecuente[]
  nombres: Record<string, string>
}>()
</script>

<template>
  <section class="tarjeta">
    <h2>{{ titulo }}</h2>
    <p v-if="!errores.length" class="nota">Sin errores registrados.</p>
    <div v-else class="tabla">
      <table>
        <thead>
          <tr>
            <th>Error</th>
            <th class="numero">Entregas</th>
            <th class="numero">Estudiantes</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="error in errores" :key="error.clave">
            <td>{{ nombres[error.clave] ?? error.clave }}</td>
            <td class="numero">{{ error.entregas }}</td>
            <td class="numero">{{ error.estudiantes }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
