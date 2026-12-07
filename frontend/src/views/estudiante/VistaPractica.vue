<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import Resultado from "../../components/Resultado.vue";
import {
  enviarEntrega,
  listarEntregas,
  obtenerEntrega,
} from "../../services/entregas";
import { obtenerPractica } from "../../services/practicas";
import { estado } from "../../store/sesion";
import type { Entrega, Practica, ResumenEntrega } from "../../types";
import { AYUDA_LENGUAJE, ESTADOS, EXTENSIONES, LENGUAJES, fecha } from "../../utils/textos";

const ruta = useRoute();
const id = Number(ruta.params.id);
const pedida = Number(ruta.query.entrega);
const borrador = `borrador:${estado.sesion?.codigo}:${id}`;

const practica = ref<Practica | null>(null);
const historial = ref<ResumenEntrega[]>([]);
const actual = ref<Entrega | null>(null);
const codigo = ref(sessionStorage.getItem(borrador) ?? "");
const error = ref("");
const enviando = ref(false);

const tamano = computed(() => new TextEncoder().encode(codigo.value).length);

watch(codigo, (texto) => {
  if (estado.sesion) sessionStorage.setItem(borrador, texto);
});

let espera: number | undefined;
let consulta = 0; // descarta respuestas de una consulta anterior

async function cargarHistorial() {
  historial.value = await listarEntregas({ practica_id: id });
}

/** Muestra una entrega y la vuelve a consultar hasta que termine. */
async function ver(numero: number, turno = ++consulta) {
  window.clearTimeout(espera);
  try {
    const entrega = await obtenerEntrega(numero);
    if (turno !== consulta) return;
    error.value = "";
    actual.value = entrega;
    if (entrega.estado === "pendiente" || entrega.estado === "en_proceso") {
      espera = window.setTimeout(() => ver(numero, turno), 1000);
    } else {
      // Mientras el docente la revisa, se consulta cada medio minuto.
      if (entrega.evaluacion?.retroalimentacion?.estado === "en_revision") {
        espera = window.setTimeout(() => ver(numero, turno), 30000);
      }
      await cargarHistorial();
    }
  } catch (e) {
    if (turno !== consulta || !estado.sesion) return;
    error.value = (e as Error).message;
    espera = window.setTimeout(() => ver(numero, turno), 5000);
  }
}

async function enviar() {
  error.value = "";
  enviando.value = true;
  try {
    const entrega = await enviarEntrega(id, codigo.value);
    historial.value.unshift(entrega);
    await ver(entrega.id);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    enviando.value = false;
  }
}

async function abrirArchivo(evento: Event) {
  const campo = evento.target as HTMLInputElement;
  const archivo = campo.files?.[0];
  campo.value = "";
  if (!archivo) return;
  if (archivo.size > 65536) {
    error.value = "El archivo supera los 64 KB.";
    return;
  }
  if (codigo.value.trim() && !(await confirmar("¿Reemplazar el código del editor?", "Reemplazar")))
    return;
  codigo.value = await archivo.text();
}

async function recuperar() {
  if (!actual.value) return;
  if (codigo.value.trim() && !(await confirmar("¿Reemplazar el código del editor?", "Reemplazar")))
    return;
  codigo.value = actual.value.codigo;
}

/** La tecla Tab inserta espacios. Con Esc se puede salir del editor con Tab. */
let salirConTab = false;
function tecla(evento: KeyboardEvent) {
  if (evento.key === "Tab" && !evento.shiftKey && !salirConTab) {
    evento.preventDefault();
    const area = evento.target as HTMLTextAreaElement;
    area.setRangeText("    ", area.selectionStart, area.selectionEnd, "end");
    codigo.value = area.value;
  }
  salirConTab = evento.key === "Escape";
}

onMounted(async () => {
  try {
    practica.value = await obtenerPractica(id);
    await cargarHistorial();
    // El panel enlaza a un intento concreto; si no, se muestra el último.
    const elegida =
      historial.value.find((e) => e.id === pedida) ?? historial.value[0];
    if (elegida) await ver(elegida.id);
  } catch (e) {
    error.value = (e as Error).message;
  }
});

onUnmounted(() => {
  consulta++;
  window.clearTimeout(espera);
});
</script>

<template>
  <div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!practica && !error">Cargando…</p>

    <template v-if="practica">
      <p v-if="practica.grupo" class="nota">{{ practica.grupo }}</p>
      <h1>{{ practica.titulo }}</h1>
      <p v-if="practica.fecha_limite" :class="practica.cerrada ? 'error' : 'aviso'">
        <template v-if="practica.cerrada">
          El plazo terminó el {{ fecha(practica.fecha_limite) }}: ya no se
          reciben entregas.
        </template>
        <template v-else>
          Puedes enviar hasta el {{ fecha(practica.fecha_limite) }}.
        </template>
      </p>
      <div class="columnas">
        <div>
          <section class="tarjeta">
            <h2>Enunciado</h2>
            <p class="enunciado">{{ practica.enunciado }}</p>
            <template v-if="practica.formato_entrada">
              <h3>Entrada</h3>
              <p class="enunciado">{{ practica.formato_entrada }}</p>
            </template>
            <template v-if="practica.formato_salida">
              <h3>Salida</h3>
              <p class="enunciado">{{ practica.formato_salida }}</p>
            </template>
            <p class="nota">
              Límites: {{ practica.limite_segundos }} s y
              {{ practica.limite_memoria_mb }} MB por caso.
            </p>
            <template v-for="(caso, i) in practica.casos" :key="i">
              <details v-if="!caso.oculto">
                <summary>Ejemplo: {{ caso.nombre }}</summary>
                <h4>Entrada</h4>
                <pre>{{ caso.entrada }}</pre>
                <h4>Salida esperada</h4>
                <pre>{{ caso.salida }}</pre>
              </details>
            </template>
          </section>

          <form class="tarjeta" @submit.prevent="enviar">
            <label for="codigo">
              Tu código en
              {{ LENGUAJES[practica.lenguaje] ?? practica.lenguaje }}
            </label>
            <p v-if="AYUDA_LENGUAJE[practica.lenguaje]" class="nota">
              {{ AYUDA_LENGUAJE[practica.lenguaje] }}
            </p>
            <textarea
              id="codigo"
              v-model="codigo"
              rows="18"
              spellcheck="false"
              autocapitalize="off"
              autocomplete="off"
              wrap="off"
              @keydown="tecla"
            />
            <p v-if="tamano > 65536" class="error">
              El código supera los 64 KB.
            </p>
            <div class="acciones">
              <button
                :disabled="
                  enviando || practica.cerrada || !codigo.trim() || tamano > 65536
                "
              >
                {{ enviando ? "Enviando…" : "Enviar" }}
              </button>
              <label class="archivo">
                o abre un archivo:
                <input
                  type="file"
                  :accept="EXTENSIONES[practica.lenguaje]"
                  @change="abrirArchivo"
                />
              </label>
            </div>
          </form>
        </div>

        <div>
          <Resultado v-if="actual" :entrega="actual" />

          <section class="tarjeta">
            <h2>Historial de intentos</h2>
            <p v-if="!historial.length">Aún no enviaste ninguna solución.</p>
            <ul v-else class="historial">
              <li v-for="entrega in historial" :key="entrega.id">
                <button
                  class="secundario"
                  :aria-current="actual?.id === entrega.id"
                  @click="ver(entrega.id)"
                >
                  Intento {{ entrega.intento }} ·
                  {{ ESTADOS[entrega.estado] }} ·
                  {{ fecha(entrega.enviada) }}
                </button>
              </li>
            </ul>
            <button v-if="actual" class="secundario" @click="recuperar">
              Copiar al editor el código del intento {{ actual.intento }}
            </button>
          </section>
        </div>
      </div>
    </template>
  </div>
</template>
