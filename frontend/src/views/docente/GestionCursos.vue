<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { onMounted, reactive, ref } from "vue";
import {
  agregarDocente,
  cambiarCurso,
  cambiarParalelosDocente,
  crearCurso,
  quitarDocente,
} from "../../services/cursos";
import { cargarCursos, cursos, elegirCurso } from "../../store/curso";
import type { Curso, DocenteCurso } from "../../types";

const error = ref("");
const aviso = ref("");
const nuevo = reactive({ nombre: "", gestion: "" });
const colega = reactive<Record<number, string>>({});
// Qué paralelos dictará el docente que se agrega: todos o algunos.
const alcance = reactive<Record<number, { todos: boolean; grupos: number[] }>>({});
// Edición de los paralelos de un docente ya agregado.
const edicion = reactive({
  curso: null as number | null,
  usuario: null as number | null,
  todos: true,
  grupos: [] as number[],
});

const alcanceDe = (c: Curso) =>
  (alcance[c.id] ??= { todos: true, grupos: [] });

const nombresDe = (c: Curso, d: DocenteCurso) =>
  d.grupos == null
    ? "Todos los paralelos"
    : d.grupos.length
    ? "Paralelo " +
      d.grupos
        .map((id) => c.lista_paralelos.find((p) => p.id === id)?.nombre ?? id)
        .join(", ")
    : "Sin paralelos asignados";

function editar(c: Curso, d: DocenteCurso) {
  edicion.curso = c.id;
  edicion.usuario = d.id;
  edicion.todos = d.grupos == null;
  edicion.grupos = [...(d.grupos ?? [])];
}

const cerrarEdicion = () => {
  edicion.curso = null;
  edicion.usuario = null;
};

const guardarEdicion = (c: Curso) =>
  intentar(async () => {
    await cambiarParalelosDocente(
      c.id,
      edicion.usuario!,
      edicion.todos ? null : edicion.grupos
    );
    cerrarEdicion();
  }, "Paralelos del docente actualizados.");
const verArchivados = ref(false);

const mostrados = () =>
  cursos.lista.filter((c) => verArchivados.value || c.activo);

async function intentar(accion: () => Promise<unknown>, exito = "") {
  error.value = "";
  aviso.value = "";
  try {
    await accion();
    aviso.value = exito;
  } catch (e) {
    error.value = (e as Error).message;
  }
  await cargarCursos().catch((e: Error) => (error.value = e.message));
}

const crear = () =>
  intentar(async () => {
    const curso = await crearCurso({
      nombre: nuevo.nombre.trim(),
      gestion: nuevo.gestion.trim(),
    });
    elegirCurso(curso.id);
    nuevo.nombre = "";
    nuevo.gestion = "";
  }, "Curso creado. Ya trabajas dentro de él.");

const alternarNombres = (c: Curso) =>
  intentar(
    () => cambiarCurso(c.id, { mostrar_nombres: !c.mostrar_nombres }),
    "Preferencia guardada."
  );

async function alternarArchivo(c: Curso) {
  if (
    c.activo &&
    !(await confirmar(
      `¿Archivar "${c.nombre}"? Los estudiantes dejarán de verlo y no se podrán inscribir; los datos se conservan.`,
      "Archivar"
    ))
  )
    return;
  intentar(
    () => cambiarCurso(c.id, { activo: !c.activo }),
    c.activo ? "Curso archivado." : "Curso reactivado."
  );
}

const agregar = (c: Curso) =>
  intentar(async () => {
    const a = alcanceDe(c);
    await agregarDocente(c.id, colega[c.id].trim(), a.todos ? null : a.grupos);
    colega[c.id] = "";
    alcance[c.id] = { todos: true, grupos: [] };
  }, "Docente agregado al curso.");

async function quitar(c: Curso, id: number, nombre: string) {
  if (!(await confirmar(`¿Quitar a ${nombre} de "${c.nombre}"?`, "Quitar"))) return;
  intentar(() => quitarDocente(c.id, id), "Docente quitado del curso.");
}

onMounted(() => cargarCursos().catch((e: Error) => (error.value = e.message)));
</script>

<template>
  <div>
    <h1>Cursos</h1>
    <p class="nota">
      Un curso es una materia en una gestión. Tiene sus propias prácticas,
      paralelos, estudiantes y docentes.
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <form class="tarjeta" @submit.prevent="crear">
      <h2>Nuevo curso</h2>
      <div class="fila">
        <label>
          Materia
          <input
            v-model="nuevo.nombre"
            required
            maxlength="120"
            placeholder="Programación I"
          />
        </label>
        <label>
          Gestión
          <input
            v-model="nuevo.gestion"
            required
            maxlength="20"
            placeholder="1/2027"
          />
        </label>
        <button>Crear curso</button>
      </div>
    </form>

    <label class="casilla">
      <input v-model="verArchivados" type="checkbox" />
      Mostrar cursos archivados
    </label>

    <p v-if="!mostrados().length" class="nota">No hay cursos para mostrar.</p>
    <section v-for="c in mostrados()" :key="c.id" class="tarjeta">
      <div class="titulo">
        <h2>
          {{ c.nombre }} · {{ c.gestion }}
          <span v-if="!c.activo" class="etiqueta">Archivado</span>
        </h2>
        <div class="acciones">
          <button
            v-if="c.activo && cursos.actual !== c.id"
            class="secundario"
            @click="elegirCurso(c.id)"
          >
            Trabajar en este curso
          </button>
          <span v-else-if="c.activo" class="etiqueta">Curso actual</span>
          <button class="secundario" @click="alternarArchivo(c)">
            {{ c.activo ? "Archivar" : "Reactivar" }}
          </button>
        </div>
      </div>
      <p class="nota">
        {{ c.paralelos }} paralelos · {{ c.estudiantes }} estudiantes ·
        {{ c.practicas }} prácticas
      </p>

      <label class="casilla">
        <input
          type="checkbox"
          :checked="c.mostrar_nombres"
          @change="alternarNombres(c)"
        />
        Mostrar nombres reales al revisar entregas
      </label>
      <p class="nota">
        Si está desactivado, en la revisión se ven solo los códigos anónimos; los
        nombres se consultan en Estudiantes.
      </p>

      <h3>Docentes del curso</h3>
      <p class="nota">
        Cada docente dicta todos los paralelos o solo algunos. Con paralelos
        elegidos, ve únicamente a los estudiantes, códigos y entregas de esos.
      </p>
      <ul class="lista-simple">
        <li v-for="d in c.docentes" :key="d.id">
          <div class="acciones">
            <span>
              {{ d.nombre }}
              <span class="nota">{{ d.correo ?? d.codigo }}</span>
              <span class="etiqueta">{{ nombresDe(c, d) }}</span>
            </span>
            <button
              v-if="c.lista_paralelos.length"
              class="secundario"
              @click="editar(c, d)"
            >
              Cambiar paralelos
            </button>
            <button
              class="secundario"
              :disabled="c.docentes.length <= 1"
              :title="
                c.docentes.length <= 1
                  ? 'Un curso debe tener al menos un docente.'
                  : undefined
              "
              @click="quitar(c, d.id, d.nombre)"
            >
              Quitar
            </button>
          </div>
          <form
            v-if="edicion.curso === c.id && edicion.usuario === d.id"
            class="alcance"
            @submit.prevent="guardarEdicion(c)"
          >
            <label class="casilla">
              <input v-model="edicion.todos" type="checkbox" />
              Todos los paralelos
            </label>
            <template v-if="!edicion.todos">
              <label v-for="p in c.lista_paralelos" :key="p.id" class="casilla">
                <input v-model="edicion.grupos" type="checkbox" :value="p.id" />
                Paralelo {{ p.nombre }}
              </label>
            </template>
            <div class="acciones">
              <button :disabled="!edicion.todos && !edicion.grupos.length">
                Guardar
              </button>
              <button type="button" class="secundario" @click="cerrarEdicion">
                Cancelar
              </button>
            </div>
          </form>
        </li>
      </ul>
      <form @submit.prevent="agregar(c)">
        <div class="fila">
          <label>
            Agregar docente por correo o código
            <input
              v-model="colega[c.id]"
              required
              maxlength="120"
              autocomplete="off"
            />
          </label>
          <button
            class="secundario"
            :disabled="!alcanceDe(c).todos && !alcanceDe(c).grupos.length"
          >
            Agregar
          </button>
        </div>
        <template v-if="c.lista_paralelos.length">
          <label class="casilla">
            <input v-model="alcanceDe(c).todos" type="checkbox" />
            Dicta todos los paralelos
          </label>
          <template v-if="!alcanceDe(c).todos">
            <label v-for="p in c.lista_paralelos" :key="p.id" class="casilla">
              <input v-model="alcanceDe(c).grupos" type="checkbox" :value="p.id" />
              Paralelo {{ p.nombre }}
            </label>
          </template>
        </template>
        <p v-else class="nota">
          Este curso aún no tiene paralelos: el docente dictará todos los que se
          creen. Después puedes limitarlo con «Cambiar paralelos».
        </p>
      </form>
    </section>
  </div>
</template>

