<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { listarPracticas } from "../../services/practicas";
import type { ResumenPractica } from "../../types";
import { LENGUAJES } from "../../utils/textos";

const practicas = ref<ResumenPractica[] | null>(null);
const error = ref("");

onMounted(async () => {
  try {
    practicas.value = await listarPracticas();
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>

<template>
  <div>
    <h1>Prácticas</h1>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="!practicas">Cargando…</p>
    <p v-else-if="!practicas.length">Todavía no hay prácticas publicadas.</p>
    <ul v-else class="lista">
      <li v-for="practica in practicas" :key="practica.id">
        <RouterLink :to="`/practicas/${practica.id}`" class="tarjeta">
          <span>
            <strong>{{ practica.titulo }}</strong>
            <span v-if="practica.curso" class="nota"> · {{ practica.curso }}</span>
          </span>
          <span class="etiqueta">{{
            LENGUAJES[practica.lenguaje] ?? practica.lenguaje
          }}</span>
        </RouterLink>
      </li>
    </ul>
  </div>
</template>
