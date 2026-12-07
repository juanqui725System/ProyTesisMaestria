<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { computed, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";
import {
  guardarRevision,
  pedirRetroalimentacion,
} from "../../services/retroalimentaciones";
import type { Entrega, Observacion, Revision } from "../../types";
import { TIPOS_OBSERVACION, fecha } from "../../utils/textos";

const props = defineProps<{ entrega: Entrega }>();
const emit = defineEmits<{ cambio: [] }>();

const retro = computed(
  () => props.entrega.evaluacion?.retroalimentacion ?? null
);
const editable = computed(
  () => retro.value?.estado === "borrador" || retro.value?.estado === "fallo"
);
const sePuedePedir = computed(
  () =>
    props.entrega.estado === "evaluada" ||
    props.entrega.estado === "no_compila"
);

// La clave local mantiene cada formulario unido a su observación.
type Fila = Observacion & { clave: number };
let siguiente = 0;
const resumen = ref("");
const fortalezas = ref("");
const filas = ref<Fila[]>([]);
const original = ref("");
const error = ref("");
const aviso = ref("");
const ocupado = ref(false);

function contenido() {
  return JSON.stringify([resumen.value, fortalezas.value, filas.value]);
}

// Se vuelve a copiar cada vez que llegan datos del servidor.
watch(
  retro,
  (datos) => {
    resumen.value = datos?.resumen ?? "";
    fortalezas.value = datos?.fortalezas ?? "";
    filas.value = (datos?.observaciones ?? []).map((o) => ({
      ...o,
      clave: siguiente++,
    }));
    original.value = contenido();
  },
  { immediate: true }
);

const sinGuardar = computed(
  () => editable.value && contenido() !== original.value
);
const sinValorar = computed(
  () => filas.value.filter((f) => f.origen === "ia" && !f.valoracion).length
);

function agregar() {
  filas.value.push({
    clave: siguiente++,
    id: null,
    origen: "docente",
    tipo: "error_logico",
    linea: 0,
    explicacion: "",
    sugerencia: "",
  });
}

async function intentar(accion: () => Promise<unknown>, exito: string) {
  error.value = "";
  aviso.value = "";
  ocupado.value = true;
  try {
    await accion();
    original.value = contenido();
    aviso.value = exito;
    emit("cambio");
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    ocupado.value = false;
  }
}

async function pedir() {
  if (
    retro.value &&
    !(await confirmar("Al generar de nuevo se reemplaza lo que escribiste. ¿Continuar?", "Continuar"))
  )
    return;
  intentar(() => pedirRetroalimentacion(props.entrega.id), "Solicitada.");
}

async function enviar(publicar: boolean) {
  if (
    publicar &&
    !(await confirmar("Una vez publicada no se puede modificar. ¿Publicar?", "Publicar"))
  )
    return;
  const revision: Revision = {
    resumen: resumen.value,
    fortalezas: fortalezas.value,
    observaciones: filas.value.map((f) => ({
      id: f.origen === "ia" ? f.id : null,
      tipo: f.tipo,
      linea: f.linea || 0,
      explicacion: f.explicacion,
      sugerencia: f.sugerencia,
      valoracion: f.valoracion ?? null,
    })),
    publicar,
  };
  intentar(
    () => guardarRevision(retro.value!.id!, revision),
    publicar ? "Publicada." : "Borrador guardado."
  );
}

onBeforeRouteLeave(async (destino) => {
  if (destino.name === "ingreso" || !sinGuardar.value) return true;
  return confirmar("Hay cambios sin guardar. ¿Salir de todos modos?", "Salir");
});
</script>

<template>
  <section class="tarjeta">
    <h2>Retroalimentación</h2>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <template v-if="!retro">
      <p class="nota">Esta entrega no tiene retroalimentación.</p>
      <button v-if="sePuedePedir" :disabled="ocupado" @click="pedir">
        Generar con IA
      </button>
    </template>

    <p
      v-else-if="retro.estado === 'pendiente' || retro.estado === 'generando'"
      class="aviso"
    >
      {{ retro.estado === "generando" ? "Generando…" : "En cola." }}
      Si no avanza, comprueba que el trabajador esté encendido y tenga la clave
      de la API.
    </p>

    <template v-else-if="retro.estado === 'fallo'">
      <p class="aviso">No se pudo generar con IA. Puedes escribirla tú.</p>
      <pre>{{ retro.fallo }}</pre>
      <button
        type="button"
        class="secundario"
        :disabled="ocupado"
        @click="pedir"
      >
        Reintentar con IA
      </button>
    </template>

    <p v-else-if="retro.estado === 'publicada'" class="exito">
      Publicada el {{ fecha(retro.publicada!) }}. Ya no se puede modificar.
    </p>

    <form v-if="editable" @submit.prevent="enviar(true)">
      <label>
        Resumen
        <textarea v-model="resumen" rows="3" maxlength="4000" />
      </label>
      <label>
        Lo que hizo bien
        <textarea v-model="fortalezas" rows="2" maxlength="4000" />
      </label>

      <p v-if="filas.some((f) => f.origen === 'ia')" class="nota">
        Valora cada observación tal como la propuso la IA. Las incorrectas no se
        muestran al estudiante; si quieres decirlo bien, agrega una tuya.
      </p>

      <fieldset v-for="(fila, i) in filas" :key="fila.clave">
        <legend>
          Observación {{ i + 1 }} ·
          {{ fila.origen === "ia" ? "propuesta por la IA" : "tuya" }}
        </legend>
        <div class="fila">
          <label>
            Tipo
            <select v-model="fila.tipo">
              <option
                v-for="(nombre, clave) in TIPOS_OBSERVACION"
                :key="clave"
                :value="clave"
              >
                {{ nombre }}
              </option>
            </select>
          </label>
          <label>
            Línea (0 si es general)
            <input v-model.number="fila.linea" type="number" min="0" />
          </label>
        </div>
        <label>
          Explicación
          <textarea
            v-model="fila.explicacion"
            required
            rows="3"
            maxlength="4000"
          />
        </label>
        <label>
          Sugerencia
          <textarea v-model="fila.sugerencia" rows="2" maxlength="4000" />
        </label>

        <div v-if="fila.origen === 'ia'" class="acciones">
          <label class="casilla">
            <input
              v-model="fila.valoracion"
              type="radio"
              value="correcta"
              :name="`valoracion-${fila.clave}`"
            />
            Correcta
          </label>
          <label class="casilla">
            <input
              v-model="fila.valoracion"
              type="radio"
              value="incorrecta"
              :name="`valoracion-${fila.clave}`"
            />
            Incorrecta
          </label>
        </div>
        <button
          v-else
          type="button"
          class="secundario"
          @click="filas.splice(i, 1)"
        >
          Quitar
        </button>
      </fieldset>

      <button
        type="button"
        class="secundario"
        :disabled="filas.length >= 30"
        @click="agregar"
      >
        Agregar observación
      </button>

      <p v-if="sinValorar" class="nota">
        Faltan valorar {{ sinValorar }} para poder publicar.
      </p>
      <div class="acciones pie">
        <button :disabled="ocupado || sinValorar > 0 || !resumen.trim()">
          Publicar
        </button>
        <!-- Sin validar el formulario: un borrador puede estar incompleto. -->
        <button
          type="button"
          class="secundario"
          :disabled="ocupado || filas.some((f) => !f.explicacion.trim())"
          @click="enviar(false)"
        >
          Guardar borrador
        </button>
      </div>
    </form>

    <ul v-else-if="retro?.estado === 'publicada'" class="hallazgos">
      <li v-for="fila in filas" :key="fila.clave">
        <strong>
          {{ TIPOS_OBSERVACION[fila.tipo] }} ·
          {{ fila.origen === "ia" ? `IA, ${fila.valoracion}` : "tuya" }}
        </strong>
        <span class="texto">{{ fila.explicacion }}</span>
        <span class="texto nota">{{ fila.sugerencia }}</span>
      </li>
    </ul>

    <p v-if="retro?.modelo" class="nota">
      Modelo: {{ retro.modelo }} · {{ retro.tokens_entrada }} tokens de entrada y
      {{ retro.tokens_salida }} de salida.
    </p>
  </section>
</template>
