<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { listarPracticas } from "../../services/practicas";
import type { ResumenPractica } from "../../types";
import { LENGUAJES, fecha } from "../../utils/textos";

const practicas = ref<ResumenPractica[] | null>(null);
const error = ref("");

/** Ejercicios agrupados por práctica, en el orden en que aparecen. */
const secciones = computed(() => {
  const mapa = new Map<string, ResumenPractica[]>();
  for (const p of practicas.value ?? []) {
    const clave = p.grupo ?? "";
    mapa.set(clave, [...(mapa.get(clave) ?? []), p]);
  }
  const hayGrupos = [...mapa.keys()].some(Boolean);
  return [...mapa.entries()].map(([nombre, lista]) => ({
    nombre: nombre || (hayGrupos ? "Otras prácticas" : ""),
    lista,
    resueltas: lista.filter((p) => p.resuelta).length,
    agrupada: Boolean(nombre),
  }));
});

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
    <template v-else>
    <section v-for="s in secciones" :key="s.nombre">
      <h2 v-if="s.nombre">
        {{ s.nombre }}
        <span v-if="s.agrupada" class="nota">
          · {{ s.resueltas }} de {{ s.lista.length }}
          {{ s.lista.length === 1 ? "resuelto" : "resueltos" }}
        </span>
      </h2>
    <ul class="lista">
      <li v-for="practica in s.lista" :key="practica.id">
        <RouterLink :to="`/practicas/${practica.id}`" class="tarjeta">
          <span>
            <strong>{{ practica.titulo }}</strong>
            <span v-if="practica.resuelta" class="exito"> ✓ Resuelto</span>
            <span v-if="practica.curso" class="nota"> · {{ practica.curso }}</span>
          </span>
          <span class="etiqueta">
            <template v-if="practica.fecha_limite">
              {{ practica.cerrada ? "Cerrada" : "Hasta" }}
              {{ fecha(practica.fecha_limite) }} ·
            </template>
            {{ LENGUAJES[practica.lenguaje] ?? practica.lenguaje }}
          </span>
        </RouterLink>
      </li>
    </ul>
    </section>
    </template>
  </div>
</template>
