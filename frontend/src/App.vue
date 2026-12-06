<script setup lang="ts">
import { computed, watch } from "vue";
import { RouterLink, RouterView, useRouter } from "vue-router";
import { inicio } from "./router/rutas";
import { salir } from "./services/acceso";
import { cargarCursos, cursos, elegirCurso } from "./store/curso";
import { estado } from "./store/sesion";

const router = useRouter();

watch(
  () => estado.sesion,
  (sesion) => {
    if (!sesion) router.push({ name: "ingreso" });
  }
);

// El docente trabaja dentro de un curso: se cargan al entrar.
watch(
  () => estado.sesion?.rol,
  (rol) => {
    if (rol === "docente") cargarCursos().catch(() => {});
  },
  { immediate: true }
);

const activos = computed(() => cursos.lista.filter((c) => c.activo));

const nombre = computed(() => {
  const s = estado.sesion;
  if (!s) return "";
  return s.rol === "docente"
    ? s.nombre ?? s.codigo
    : s.apodo ?? s.nombre ?? s.correo ?? s.codigo;
});

function cambiarCurso(evento: Event) {
  elegirCurso(Number((evento.target as HTMLSelectElement).value));
}

// Cambiar de curso reinicia la pantalla para que cargue sus datos.
// La página de Cursos no depende del curso elegido: no se reinicia, para que
// conserve sus mensajes al crear o cambiar uno.
const clave = (ruta: string) =>
  ruta === "/docente/cursos" ? ruta : `${ruta}:${cursos.actual ?? ""}`;
</script>

<template>
  <div>
    <header v-if="estado.sesion">
      <RouterLink :to="inicio()" class="marca"
        >Evaluador de prácticas</RouterLink
      >
      <label v-if="estado.sesion.rol === 'docente' && activos.length" class="curso">
        <span class="solo-lectores">Curso</span>
        <select
          :value="cursos.actual ?? ''"
          aria-label="Curso"
          @change="cambiarCurso"
        >
          <option v-for="c in activos" :key="c.id" :value="c.id">
            {{ c.nombre }} · {{ c.gestion }}
          </option>
        </select>
      </label>
      <nav v-if="estado.sesion.rol === 'docente'">
        <RouterLink to="/docente/panel">Panel</RouterLink>
        <RouterLink to="/docente/practicas">Prácticas</RouterLink>
        <RouterLink to="/docente/estudiantes">Estudiantes</RouterLink>
        <RouterLink to="/docente/entregas">Entregas</RouterLink>
        <RouterLink to="/docente/cursos">Cursos</RouterLink>
        <RouterLink v-if="estado.sesion.administrador" to="/docente/docentes">
          Docentes
        </RouterLink>
      </nav>
      <nav v-else>
        <!-- exact: «Inicio» no se marca en las demás páginas. -->
        <RouterLink to="/" exact-active-class="router-link-active">
          Inicio
        </RouterLink>
        <RouterLink to="/practicas">Prácticas</RouterLink>
      </nav>
      <span class="usuario">{{ nombre }}</span>
      <button class="secundario" @click="salir()">Salir</button>
    </header>
    <main>
      <!-- La clave reinicia la vista al cambiar de ruta o de curso. -->
      <RouterView v-slot="{ Component, route }">
        <component :is="Component" :key="clave(route.path)" />
      </RouterView>
    </main>
  </div>
</template>
