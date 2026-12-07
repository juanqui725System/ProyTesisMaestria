<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { reactive, ref, watch } from "vue";
import {
  crearGrupo,
  editarGrupo,
  eliminarGrupo,
} from "../../services/usuarios";
import type { Grupo, TipoGrupo } from "../../types";

const props = defineProps<{ cursoId: number; grupos: Grupo[] }>();
const emit = defineEmits<{ cambio: [] }>();

const nuevo = reactive({ nombre: "", tipo: "experimental" as TipoGrupo });
// Copia editable de cada grupo, para detectar qué cambió.
const copia = reactive<Record<number, { nombre: string; tipo: TipoGrupo }>>({});
const error = ref("");
const aviso = ref("");

watch(
  () => props.grupos,
  (grupos) => {
    for (const g of grupos) copia[g.id] = { nombre: g.nombre, tipo: g.tipo };
  },
  { immediate: true }
);

const modificado = (g: Grupo) =>
  copia[g.id]?.nombre.trim() !== g.nombre || copia[g.id]?.tipo !== g.tipo;

async function intentar(accion: () => Promise<unknown>, exito: string) {
  error.value = "";
  aviso.value = "";
  try {
    await accion();
    aviso.value = exito;
  } catch (e) {
    error.value = (e as Error).message;
  }
  emit("cambio");
}

const crear = () =>
  intentar(async () => {
    await crearGrupo({
      curso_id: props.cursoId,
      ...nuevo,
      nombre: nuevo.nombre.trim(),
    });
    nuevo.nombre = "";
  }, "Paralelo creado.");

const guardar = (g: Grupo) =>
  intentar(
    () => editarGrupo(g.id, { ...copia[g.id], nombre: copia[g.id].nombre.trim() }),
    "Paralelo actualizado."
  );

async function eliminar(g: Grupo) {
  if (!(await confirmar(`¿Eliminar el paralelo "${g.nombre}"?`, "Eliminar"))) return;
  intentar(() => eliminarGrupo(g.id), "Paralelo eliminado.");
}

const vacio = (g: Grupo) => !g.estudiantes && !g.codigos;
</script>

<template>
  <section class="tarjeta">
    <h2>Paralelos</h2>
    <p class="nota">
      El tipo es la condición del estudio y decide si los estudiantes reciben
      retroalimentación de la IA: el de control no la recibe. Una vez que hay
      entregas, el tipo ya no puede cambiar; el nombre sí.
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <p v-if="!grupos.length" class="nota">Todavía no hay paralelos.</p>
    <div v-else class="tabla">
      <table>
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Tipo</th>
            <th class="numero">Estudiantes</th>
            <th class="numero">Códigos</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="g in grupos" :key="g.id">
            <td>
              <input
                v-model="copia[g.id].nombre"
                required
                maxlength="80"
                :aria-label="`Nombre del paralelo ${g.nombre}`"
              />
            </td>
            <td>
              <select
                v-model="copia[g.id].tipo"
                :disabled="g.con_entregas"
                :title="
                  g.con_entregas
                    ? 'Ya hay entregas: el tipo no se puede cambiar.'
                    : undefined
                "
                :aria-label="`Tipo del paralelo ${g.nombre}`"
              >
                <option value="experimental">experimental</option>
                <option value="control">control</option>
              </select>
            </td>
            <td class="numero">{{ g.estudiantes }}</td>
            <td class="numero">{{ g.codigos }}</td>
            <td class="acciones">
              <button
                class="secundario"
                :disabled="!modificado(g) || !copia[g.id].nombre.trim()"
                @click="guardar(g)"
              >
                Guardar cambios
              </button>
              <button
                class="secundario"
                :disabled="!vacio(g)"
                :title="
                  vacio(g)
                    ? undefined
                    : 'Solo se elimina un grupo sin estudiantes ni códigos.'
                "
                @click="eliminar(g)"
              >
                Eliminar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <form class="fila" @submit.prevent="crear">
      <label>
        Nuevo paralelo
        <input v-model="nuevo.nombre" required maxlength="80" placeholder="A" />
      </label>
      <label>
        Tipo
        <select v-model="nuevo.tipo">
          <option value="experimental">experimental</option>
          <option value="control">control</option>
        </select>
      </label>
      <button class="secundario">Crear paralelo</button>
    </form>
  </section>
</template>
