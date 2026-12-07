<script setup lang="ts">
import { ref, watch } from "vue";
import { ponerNota } from "../../services/entregas";
import type { NotaEntrega } from "../../types";

const props = defineProps<{ entregaId: number; nota: NotaEntrega }>();
const emit = defineEmits<{ cambio: [] }>();

const valor = ref<number | null>(props.nota.docente);
const error = ref("");
const guardando = ref(false);

watch(
  () => props.nota.docente,
  (nueva) => (valor.value = nueva)
);

const NOMBRES: Record<string, string> = {
  compila: "Compila",
  casos: "Casos de prueba",
  alertas: "Alertas",
  complejidad: "Complejidad",
  duplicacion: "Código repetido",
};

async function guardar(nueva: number | null) {
  error.value = "";
  guardando.value = true;
  try {
    await ponerNota(props.entregaId, nueva);
    emit("cambio");
  } catch (e) {
    error.value = (e as Error).message;
  }
  guardando.value = false;
}
</script>

<template>
  <section class="tarjeta">
    <h2>Tu nota</h2>
    <p v-if="!nota.se_puede_calificar" class="nota">
      Se podrá calificar cuando la entrega tenga un resultado.
    </p>
    <template v-else>
      <p class="nota">
        Califica de 0 a 100 según tu criterio. Al guardarla verás la nota del
        sistema; así la tuya no se influye. El estudiante no ve ninguna de las
        dos.
      </p>
      <form class="fila" @submit.prevent="valor !== null && guardar(valor)">
        <label>
          Nota (0 a 100)
          <input
            v-model.number="valor"
            type="number"
            min="0"
            max="100"
            step="0.5"
            required
          />
        </label>
        <button :disabled="guardando || valor === null">Guardar nota</button>
        <button
          v-if="nota.docente !== null"
          type="button"
          class="secundario"
          :disabled="guardando"
          @click="guardar(null)"
        >
          Borrar
        </button>
      </form>
      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <template v-if="nota.sistema">
        <h3>
          Nota del sistema: {{ nota.sistema.total }}
          <span class="etiqueta">rúbrica v{{ nota.version }}</span>
        </h3>
        <p class="nota">
          Diferencia con tu nota:
          {{ Math.round((nota.sistema.total - (nota.docente ?? 0)) * 10) / 10 }}
          puntos.
          <template v-if="!nota.sistema.completa">
            No se pudo medir la calidad del código; la nota se calculó con los
            demás criterios.
          </template>
        </p>
        <div class="tabla">
          <table>
            <thead>
              <tr>
                <th>Criterio</th>
                <th class="numero">Puntos</th>
                <th>Cómo se calcula</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(c, clave) in nota.sistema.criterios" :key="clave">
                <td>{{ NOMBRES[clave] ?? clave }}</td>
                <td class="numero">
                  <template v-if="c.medido">{{ c.puntos }} / {{ c.maximo }}</template>
                  <template v-else>sin medir</template>
                </td>
                <td class="nota">{{ nota.descripcion[clave] }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
    </template>
  </section>
</template>
