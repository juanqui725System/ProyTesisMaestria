<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { obtenerMiPanel } from "../../services/panel";
import type { MiPanel, ReferenciaEntrega } from "../../types";
import { ESTADOS, REGLAS, VEREDICTOS, fecha } from "../../utils/textos";

const panel = ref<MiPanel | null>(null);
const error = ref("");

const ESTADOS_PRACTICA = {
  sin_enviar: "Sin enviar",
  en_curso: "Por resolver",
  resuelta: "Resuelta",
};
const nombresVeredicto: Record<string, string> = {
  ...VEREDICTOS,
  no_compila: ESTADOS.no_compila,
};

const pendientes = computed(
  () => panel.value?.practicas.filter((p) => p.estado !== "resuelta") ?? []
);
const hayErrores = computed(
  () =>
    panel.value &&
    (panel.value.errores.veredictos.length ||
      panel.value.errores.reglas.length)
);

const enlace = (r: ReferenciaEntrega) =>
  `/practicas/${r.practica_id}?entrega=${r.entrega}`;

onMounted(async () => {
  try {
    panel.value = await obtenerMiPanel();
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>

<template>
  <div>
    <h1>Inicio</h1>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-else-if="!panel">Cargando…</p>

    <template v-else>
      <p class="total">
        Resolviste {{ panel.resueltas }} de {{ panel.publicadas }} prácticas
      </p>

      <section
        v-if="panel.retroalimentaciones.length"
        class="tarjeta destacada"
      >
        <h2>Retroalimentación de tu docente</h2>
        <ul class="lista-simple">
          <li v-for="r in panel.retroalimentaciones" :key="r.entrega">
            <RouterLink :to="enlace(r)">
              {{ r.practica }} · intento {{ r.intento }}
            </RouterLink>
            <span class="recorte">{{ r.resumen }}</span>
            <span class="nota">Publicada el {{ fecha(r.publicada) }}</span>
          </li>
        </ul>
      </section>

      <section class="tarjeta">
        <h2>Por hacer</h2>
        <p v-if="!panel.publicadas" class="nota">
          Todavía no hay prácticas publicadas.
        </p>
        <p v-else-if="!pendientes.length">
          Resolviste todas las prácticas publicadas.
        </p>
        <ul v-else class="lista-simple">
          <li v-for="p in pendientes" :key="p.id">
            <RouterLink :to="`/practicas/${p.id}`">{{ p.titulo }}</RouterLink>
            <span class="nota">
              {{ ESTADOS_PRACTICA[p.estado] }}
              <template v-if="p.intentos">
                · intentos: {{ p.intentos }}
                <template v-if="p.mejor !== null">
                  · tu mejor resultado: {{ p.mejor }} de {{ p.casos }} casos
                </template>
              </template>
            </span>
          </li>
        </ul>
      </section>

      <div class="columnas">
        <section class="tarjeta">
          <h2>Tus últimos intentos</h2>
          <p v-if="!panel.recientes.length" class="nota">
            Aún no enviaste ninguna solución.
          </p>
          <ul v-else class="lista-simple">
            <li v-for="r in panel.recientes" :key="r.entrega">
              <RouterLink :to="enlace(r)">
                {{ r.practica }} · intento {{ r.intento }}
              </RouterLink>
              <span class="nota">
                {{ ESTADOS[r.estado] }}
                <template v-if="r.estado === 'evaluada'">
                  · {{ r.superados }} de {{ r.totales }} casos
                </template>
                · {{ fecha(r.enviada) }}
              </span>
            </li>
          </ul>
        </section>

        <section class="tarjeta">
          <h2>Lo que más se te repite</h2>
          <p v-if="!hayErrores" class="nota">Sin errores registrados.</p>
          <template v-if="panel.errores.veredictos.length">
            <h3>En los resultados</h3>
            <ul class="lista-simple">
              <li v-for="e in panel.errores.veredictos" :key="e.clave">
                {{ nombresVeredicto[e.clave] ?? e.clave }}
                <span class="nota">En {{ e.entregas }} de tus intentos</span>
              </li>
            </ul>
          </template>
          <template v-if="panel.errores.reglas.length">
            <h3>En tu código</h3>
            <ul class="lista-simple">
              <li v-for="e in panel.errores.reglas" :key="e.clave">
                {{ REGLAS[e.clave] ?? e.clave }}
                <span class="nota">En {{ e.entregas }} de tus intentos</span>
              </li>
            </ul>
          </template>
        </section>
      </div>

      <RouterLink to="/practicas">Ver todas las prácticas</RouterLink>
    </template>
  </div>
</template>
