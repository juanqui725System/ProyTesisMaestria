<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { onMounted, reactive, ref, watch } from "vue";
import {
  cambiarInscripcion,
  crearInscripcion,
  eliminarInscripcion,
  listarInscripciones,
} from "../../services/inscripciones";
import type { Grupo, Inscripcion } from "../../types";

const props = defineProps<{ cursoId: number; grupos: Grupo[] }>();
// Avisa a la página para que actualice los contadores de los grupos.
const emit = defineEmits<{ cambio: [] }>();

const codigos = ref<Inscripcion[]>([]);
const nuevo = reactive({ grupo_id: null as number | null, vence: "" });
const error = ref("");
const aviso = ref("");
const hoy = new Date().toLocaleDateString("en-CA"); // AAAA-MM-DD

async function cargar() {
  codigos.value = await listarInscripciones(props.cursoId);
}

async function intentar(accion: () => Promise<unknown>, exito = "") {
  error.value = "";
  aviso.value = "";
  try {
    await accion();
    aviso.value = exito;
    await cargar();
    emit("cambio");
  } catch (e) {
    error.value = (e as Error).message;
  }
}

// Si se renombra o elimina un grupo, la lista de códigos se actualiza.
watch(
  () => props.grupos,
  () => cargar().catch(() => {})
);

// Fecha editable de cada código ("" = sin vencimiento).
const fechas = reactive<Record<number, string>>({});

watch(codigos, (lista) => {
  for (const c of lista) fechas[c.id] = c.vence ?? "";
});

const fechaCambiada = (c: Inscripcion) => (fechas[c.id] ?? "") !== (c.vence ?? "");

const guardarFecha = (c: Inscripcion) =>
  intentar(
    () => cambiarInscripcion(c.id, { vence: fechas[c.id] || null }),
    "Fecha actualizada."
  );

async function eliminar(c: Inscripcion) {
  if (!(await confirmar(`¿Eliminar el código ${c.codigo}?`, "Eliminar"))) return;
  intentar(() => eliminarInscripcion(c.id), "Código eliminado.");
}

const crear = () =>
  intentar(async () => {
    await crearInscripcion(nuevo.grupo_id!, nuevo.vence || null);
    nuevo.vence = "";
  }, "Código creado.");

const alternar = (codigo: Inscripcion) =>
  intentar(
    () => cambiarInscripcion(codigo.id, { activo: !codigo.activo }),
    codigo.activo ? "Código desactivado." : "Código activado."
  );

async function copiar(codigo: Inscripcion) {
  const enlace = `${location.origin}/registro?codigo=${codigo.codigo}`;
  try {
    await navigator.clipboard.writeText(enlace);
    aviso.value = `Enlace copiado: ${enlace}`;
    error.value = "";
  } catch {
    aviso.value = "";
    error.value = `No se pudo copiar. El enlace es: ${enlace}`;
  }
}

function estado(codigo: Inscripcion) {
  if (!codigo.activo) return "Desactivado";
  return codigo.vigente ? "Vigente" : "Vencido";
}

onMounted(() => cargar().catch((e: Error) => (error.value = e.message)));
</script>

<template>
  <section class="tarjeta">
    <h2>Códigos de inscripción</h2>
    <p class="nota">
      Entrega un código a cada paralelo. Los estudiantes se registran solos, o se
      unen desde su cuenta si ya tienen una, y el código los ubica en el paralelo. Desactívalo si se difunde fuera
      del curso.
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <p v-if="!grupos.length" class="aviso">
      Crea primero un paralelo para poder generar su código.
    </p>
    <form v-else class="fila" @submit.prevent="crear">
      <label>
        Paralelo
        <select v-model="nuevo.grupo_id" required>
          <option :value="null" disabled>Elige un paralelo</option>
          <option v-for="g in grupos" :key="g.id" :value="g.id">
            {{ g.nombre }} ({{ g.tipo }})
          </option>
        </select>
      </label>
      <label>
        Vence el (opcional)
        <input v-model="nuevo.vence" type="date" :min="hoy" />
      </label>
      <button>Crear código</button>
    </form>

    <div v-if="codigos.length" class="tabla">
      <table>
        <thead>
          <tr>
            <th>Código</th>
            <th>Paralelo</th>
            <th>Vence</th>
            <th class="numero">Registrados</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in codigos" :key="c.id">
            <td><strong class="clave-codigo">{{ c.codigo }}</strong></td>
            <td>{{ c.grupo }}</td>
            <td>
              <div class="acciones">
                <input
                  v-model="fechas[c.id]"
                  type="date"
                  :aria-label="`Vencimiento del código ${c.codigo}`"
                />
                <button
                  v-if="fechaCambiada(c)"
                  class="secundario"
                  @click="guardarFecha(c)"
                >
                  Guardar fecha
                </button>
              </div>
            </td>
            <td class="numero">{{ c.registrados }}</td>
            <td>{{ estado(c) }}</td>
            <td class="acciones">
              <button class="secundario" @click="copiar(c)">
                Copiar enlace
              </button>
              <button class="secundario" @click="alternar(c)">
                {{ c.activo ? "Desactivar" : "Activar" }}
              </button>
              <button
                class="secundario"
                :disabled="c.registrados > 0"
                :title="
                  c.registrados
                    ? 'Ya hay estudiantes registrados: puedes desactivarlo.'
                    : undefined
                "
                @click="eliminar(c)"
              >
                Eliminar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
