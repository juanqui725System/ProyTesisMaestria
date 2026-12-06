<script setup lang="ts">
import { watch } from "vue";
import { RouterLink, RouterView, useRouter } from "vue-router";
import { inicio } from "./router/rutas";
import { salir } from "./services/acceso";
import { estado } from "./store/sesion";

const router = useRouter();

watch(
  () => estado.sesion,
  (sesion) => {
    if (!sesion) router.push({ name: "ingreso" });
  }
);
</script>

<template>
  <div>
    <header v-if="estado.sesion">
      <RouterLink :to="inicio()" class="marca"
        >Evaluador de prácticas</RouterLink
      >
      <nav v-if="estado.sesion.rol === 'docente'">
        <RouterLink to="/docente/panel">Panel</RouterLink>
      <RouterLink to="/docente/practicas">Prácticas</RouterLink>
        <RouterLink to="/docente/estudiantes">Estudiantes</RouterLink>
        <RouterLink to="/docente/entregas">Entregas</RouterLink>
      </nav>
      <nav v-else>
        <!-- exact: «Inicio» no se marca en las demás páginas. -->
        <RouterLink to="/" exact-active-class="router-link-active">
          Inicio
        </RouterLink>
        <RouterLink to="/practicas">Prácticas</RouterLink>
      </nav>
      <span class="usuario">{{
        estado.sesion.correo ?? estado.sesion.codigo
      }}</span>
      <button class="secundario" @click="salir()">Salir</button>
    </header>
    <main>
      <!-- La clave reinicia la vista al cambiar de ruta. -->
      <RouterView v-slot="{ Component, route }">
        <component :is="Component" :key="route.path" />
      </RouterView>
    </main>
  </div>
</template>
