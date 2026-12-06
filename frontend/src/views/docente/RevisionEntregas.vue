<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import SinCurso from "../../components/docente/SinCurso.vue";
import { listarEntregas } from "../../services/entregas";
import { listarPracticas } from "../../services/practicas";
import { listarEstudiantes, listarGrupos } from "../../services/usuarios";
import { cursos } from "../../store/curso";
import type {
  EstadoEntrega,
  EstadoRetro,
  Estudiante,
  Grupo,
  ResumenEntrega,
  ResumenPractica,
} from "../../types";
import { ESTADOS, ESTADOS_RETRO, fecha } from "../../utils/textos";

const PAGINA = 50;
const ruta = useRoute();
const router = useRouter();

const numero = (valor: unknown) => Number(valor) || undefined;

// Los filtros se guardan en la dirección: al volver del detalle se conservan.
const filtros = reactive({
  practica_id: numero(ruta.query.practica_id),
  grupo_id: numero(ruta.query.grupo_id),
  usuario_id: numero(ruta.query.usuario_id),
  estado: ruta.query.estado as EstadoEntrega | undefined,
  retroalimentacion: ruta.query.retroalimentacion as EstadoRetro | undefined,
});

const practicas = ref<ResumenPractica[]>([]);
const grupos = ref<Grupo[]>([]);
const estudiantes = ref<Estudiante[]>([]);
const entregas = ref<ResumenEntrega[]>([]);
const hayMas = ref(false);
const cargando = ref(true);
const error = ref("");
let consulta = 0;

async function cargar(mas = false) {
  const turno = ++consulta;
  cargando.value = true;
  error.value = "";
  try {
    const pagina = await listarEntregas({
      ...filtros,
      curso_id: cursos.actual ?? undefined,
      limite: PAGINA,
      desde: mas ? entregas.value.length : 0,
    });
    if (turno !== consulta) return;
    // Si llegaron entregas nuevas entre páginas, se evitan las repetidas.
    const vistas = new Set(mas ? entregas.value.map((e) => e.id) : []);
    const nuevas = pagina.filter((e) => !vistas.has(e.id));
    entregas.value = mas ? [...entregas.value, ...nuevas] : nuevas;
    hayMas.value = pagina.length === PAGINA;
  } catch (e) {
    if (turno === consulta) error.value = (e as Error).message;
  } finally {
    if (turno === consulta) cargando.value = false;
  }
}

watch(filtros, () => {
  const query = Object.fromEntries(
    Object.entries(filtros)
      .filter(([, valor]) => valor !== undefined)
      .map(([campo, valor]) => [campo, String(valor)])
  );
  router.replace({ query });
  cargar();
});

onMounted(async () => {
  cargar();
  if (cursos.actual === null) return;
  try {
    [practicas.value, grupos.value, estudiantes.value] = await Promise.all([
      listarPracticas(cursos.actual),
      listarGrupos(cursos.actual),
      listarEstudiantes(cursos.actual),
    ]);
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>

<template>
  <div>
    <SinCurso />
    <div class="titulo">
      <h1>Entregas</h1>
      <button class="secundario" :disabled="cargando" @click="cargar()">
        Actualizar
      </button>
    </div>

    <div class="tarjeta fila">
      <label>
        Práctica
        <select v-model="filtros.practica_id">
          <option :value="undefined">Todas</option>
          <option v-for="p in practicas" :key="p.id" :value="p.id">
            {{ p.titulo }}
          </option>
        </select>
      </label>
      <label>
        Grupo
        <select v-model="filtros.grupo_id">
          <option :value="undefined">Todos</option>
          <option v-for="g in grupos" :key="g.id" :value="g.id">
            {{ g.nombre }}
          </option>
        </select>
      </label>
      <label>
        Estudiante
        <select v-model="filtros.usuario_id">
          <option :value="undefined">Todos</option>
          <option v-for="u in estudiantes" :key="u.id" :value="u.id">
            {{ u.codigo }}
          </option>
        </select>
      </label>
      <label>
        Estado
        <select v-model="filtros.estado">
          <option :value="undefined">Todos</option>
          <option
            v-for="(nombre, clave) in ESTADOS"
            :key="clave"
            :value="clave"
          >
            {{ nombre }}
          </option>
        </select>
      </label>
      <label>
        Retroalimentación
        <select v-model="filtros.retroalimentacion">
          <option :value="undefined">Todas</option>
          <option
            v-for="(nombre, clave) in ESTADOS_RETRO"
            :key="clave"
            :value="clave"
          >
            {{ nombre }}
          </option>
        </select>
      </label>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="cargando">Cargando…</p>
    <p v-else-if="!entregas.length && !error">
      No hay entregas con esos filtros.
    </p>

    <div v-if="entregas.length" class="tarjeta tabla">
      <table>
        <thead>
          <tr>
            <th>Estudiante</th>
            <th>Práctica</th>
            <th>Intento</th>
            <th>Estado</th>
            <th>Casos</th>
            <th>Alertas</th>
            <th>Retroalimentación</th>
            <th>Enviada</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="e in entregas" :key="e.id">
            <td>
              {{ e.estudiante }}
              <span v-if="e.nombre" class="nota">{{ e.nombre }}</span>
            </td>
            <td>{{ e.practica }}</td>
            <td>{{ e.intento }}</td>
            <td>{{ ESTADOS[e.estado] }}</td>
            <td>
              {{
                e.estado === "evaluada"
                  ? `${e.casos_superados} de ${e.casos_totales}`
                  : "—"
              }}
            </td>
            <td>{{ e.alertas ?? "—" }}</td>
            <td>
              {{
                e.retroalimentacion ? ESTADOS_RETRO[e.retroalimentacion] : "—"
              }}
            </td>
            <td>{{ fecha(e.enviada) }}</td>
            <td>
              <RouterLink :to="`/docente/entregas/${e.id}`">Revisar</RouterLink>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <button
      v-if="hayMas"
      class="secundario"
      :disabled="cargando"
      @click="cargar(true)"
    >
      Cargar más
    </button>
  </div>
</template>
