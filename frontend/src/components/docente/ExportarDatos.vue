<script setup lang="ts">
import { ref } from "vue";
import { descargar, type Archivo, type Formato } from "../../services/exportar";

const props = defineProps<{ cursoId: number }>();
const error = ref("");
const bajando = ref<Archivo | null>(null);
const formato = ref<Formato>("excel");

async function bajar(archivo: Archivo) {
  error.value = "";
  bajando.value = archivo;
  try {
    await descargar(archivo, props.cursoId, formato.value);
  } catch (e) {
    error.value = (e as Error).message;
  }
  bajando.value = null;
}
</script>

<template>
  <section class="tarjeta">
    <h2>Exportar datos</h2>
    <p class="nota">
      Archivos CSV del curso para analizarlos en SPSS, Excel o R. Son anónimos:
      usan el código del estudiante y no incluyen nombres ni correos. Solo
      incluyen los paralelos que dictas. Un campo vacío significa «sin dato», no
      cero.
    </p>
    <label>
      Formato
      <select v-model="formato">
        <option value="excel">Excel en español (punto y coma, decimales con coma)</option>
        <option value="estandar">Estándar para SPSS o R (coma, decimales con punto)</option>
      </select>
    </label>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div class="acciones">
      <button
        class="secundario"
        :disabled="bajando !== null"
        @click="bajar('entregas')"
      >
        Descargar entregas (una fila por entrega)
      </button>
      <button
        class="secundario"
        :disabled="bajando !== null"
        @click="bajar('estudiantes')"
      >
        Descargar estudiantes (una fila por estudiante)
      </button>
    </div>
  </section>
</template>
