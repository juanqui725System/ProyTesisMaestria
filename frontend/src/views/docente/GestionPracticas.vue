<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import SinCurso from "../../components/docente/SinCurso.vue";
import { eliminarPractica, listarPracticas } from "../../services/practicas";
import { cursos } from "../../store/curso";
import type { ResumenPractica } from "../../types";
import { LENGUAJES } from "../../utils/textos";

const practicas = ref<ResumenPractica[] | null>(null);
const error = ref("");

async function cargar() {
  if (cursos.actual === null) return;
  practicas.value = await listarPracticas(cursos.actual);
}

async function eliminar(practica: ResumenPractica) {
  if (!confirm(`¿Eliminar la práctica "${practica.titulo}"?`)) return;
  error.value = "";
  try {
    await eliminarPractica(practica.id);
    await cargar();
  } catch (e) {
    error.value = (e as Error).message;
  }
}

onMounted(async () => {
  try {
    await cargar();
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>

<template>
  <div>
    <SinCurso />
    <div class="titulo">
      <h1>Prácticas</h1>
      <RouterLink
        v-if="cursos.actual !== null"
        to="/docente/practicas/nueva"
        class="boton"
        >Nueva práctica</RouterLink
      >
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="!practicas && !error && cursos.actual !== null">Cargando…</p>
    <p v-else-if="practicas && !practicas.length">
      Todavía no creaste prácticas.
    </p>
    <div v-else-if="practicas" class="tarjeta tabla">
      <table>
        <thead>
          <tr>
            <th>Título</th>
            <th>Lenguaje</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="practica in practicas" :key="practica.id">
            <td>{{ practica.titulo }}</td>
            <td>{{ LENGUAJES[practica.lenguaje] ?? practica.lenguaje }}</td>
            <td>{{ practica.publicada ? "Publicada" : "Borrador" }}</td>
            <td class="acciones">
              <RouterLink :to="`/docente/practicas/${practica.id}`"
                >Editar</RouterLink
              >
              <RouterLink
                :to="`/docente/practicas/nueva?copiar=${practica.id}`"
              >
                Duplicar
              </RouterLink>
              <RouterLink :to="`/docente/entregas?practica_id=${practica.id}`">
                Entregas
              </RouterLink>
              <button class="secundario" @click="eliminar(practica)">
                Eliminar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
