<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import NotaDocente from "../../components/docente/NotaDocente.vue";
import RevisionRetroalimentacion from "../../components/docente/RevisionRetroalimentacion.vue";
import Resultado from "../../components/Resultado.vue";
import { obtenerEntrega, reevaluarEntrega } from "../../services/entregas";
import type { Entrega } from "../../types";
import { fecha } from "../../utils/textos";

const id = Number(useRoute().params.id);
const router = useRouter();
const entrega = ref<Entrega | null>(null);
const error = ref("");
const pidiendo = ref(false);
let espera: number | undefined;
let activa = true;

async function cargar() {
  window.clearTimeout(espera);
  try {
    const datos = await obtenerEntrega(id);
    if (!activa) return;
    entrega.value = datos;
    error.value = "";
    const retro = datos.evaluacion?.retroalimentacion?.estado;
    if (datos.estado === "pendiente" || datos.estado === "en_proceso") {
      espera = window.setTimeout(cargar, 1000);
    } else if (retro === "pendiente" || retro === "generando") {
      espera = window.setTimeout(cargar, 3000);
    }
  } catch (e) {
    if (activa) error.value = (e as Error).message;
  }
}

async function reevaluar() {
  pidiendo.value = true;
  try {
    await reevaluarEntrega(id);
    await cargar();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    pidiendo.value = false;
  }
}

/** Vuelve a la lista con los filtros que tenía. */
function volver() {
  if (window.history.state?.back) router.back();
  else router.push("/docente/entregas");
}

onMounted(cargar);
onUnmounted(() => {
  activa = false;
  window.clearTimeout(espera);
});
</script>

<template>
  <div>
    <button class="secundario" @click="volver">Volver</button>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!entrega && !error">Cargando…</p>

    <template v-if="entrega">
      <h1>{{ entrega.practica }}</h1>
      <p>
        Estudiante <strong>{{ entrega.estudiante }}</strong>
        <template v-if="entrega.nombre"> ({{ entrega.nombre }})</template> · intento
        {{ entrega.intento }} ·
        {{ fecha(entrega.enviada) }}
      </p>
      <div class="columnas">
        <section class="tarjeta">
          <h2>Código</h2>
          <pre class="codigo">{{ entrega.codigo }}</pre>
        </section>
        <div>
          <NotaDocente
            v-if="entrega.nota"
            :entrega-id="entrega.id"
            :nota="entrega.nota"
            @cambio="cargar"
          />
          <RevisionRetroalimentacion :entrega="entrega" @cambio="cargar" />
          <Resultado :entrega="entrega" docente />
          <button
            v-if="entrega.estado === 'error_sistema'"
            :disabled="pidiendo"
            @click="reevaluar"
          >
            Volver a evaluar
          </button>
        </div>
      </div>
    </template>
  </div>
</template>
