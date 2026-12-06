<script setup lang="ts">
import { RouterLink } from "vue-router";
import { cursos } from "../../store/curso";
</script>

<template>
  <section v-if="cursos.cargado && cursos.actual === null" class="tarjeta sin-curso">
    <h2>Todavía no tienes un curso</h2>
    <p>
      Todo se organiza por curso: prácticas, paralelos, estudiantes y entregas.
      Crea el primero para empezar.
    </p>
    <RouterLink to="/docente/cursos" class="boton">Ir a Cursos</RouterLink>
  </section>
</template>
