<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { computed, onMounted, reactive, ref } from "vue";
import { RouterLink } from "vue-router";
import CodigosInscripcion from "../../components/docente/CodigosInscripcion.vue";
import GruposEditor from "../../components/docente/GruposEditor.vue";
import SinCurso from "../../components/docente/SinCurso.vue";
import {
  cambiarEstudiante,
  cambiarMatricula,
  crearEstudiante,
  listarEstudiantes,
  listarGrupos,
} from "../../services/usuarios";
import { cursoActual, cursos } from "../../store/curso";
import type { Estudiante, Grupo } from "../../types";

type Campo = "codigo" | "correo" | "nombre" | "clave";

const grupos = ref<Grupo[]>([]);
const estudiantes = ref<Estudiante[] | null>(null);
const error = ref("");
const aviso = ref("");

const nuevo = reactive({
  codigo: "",
  clave: "",
  grupo_id: null as number | null,
});

// Una sola edición a la vez: qué estudiante, qué dato y el valor nuevo.
const edicion = reactive({
  id: null as number | null,
  campo: null as Campo | null,
  valor: "",
  apellidos: "",
  apodo: "",
});

const grupoDe = (id: number) => grupos.value.find((g) => g.id === id);
const hayEstudiantes = computed(() => (estudiantes.value?.length ?? 0) > 0);
const activos = computed(
  () => estudiantes.value?.filter((e) => e.matricula_activa).length ?? 0
);
const retirados = computed(() => (estudiantes.value?.length ?? 0) - activos.value);

async function cargar() {
  if (cursos.actual === null) return;
  [grupos.value, estudiantes.value] = await Promise.all([
    listarGrupos(cursos.actual),
    listarEstudiantes(cursos.actual),
  ]);
}

/** Ejecuta una acción, muestra su resultado y vuelve a cargar las listas. */
async function intentar(accion: () => Promise<unknown>, exito = "") {
  error.value = "";
  aviso.value = "";
  try {
    await accion();
    aviso.value = exito;
  } catch (e) {
    error.value = (e as Error).message;
  }
  await cargar().catch((e: Error) => (error.value = e.message));
}

const guardarEstudiante = () =>
  intentar(async () => {
    await crearEstudiante({
      grupo_id: nuevo.grupo_id!,
      codigo: nuevo.codigo.trim(),
      clave: nuevo.clave,
    });
    nuevo.codigo = "";
    nuevo.clave = "";
  }, "Estudiante registrado.");

function abrir(e: Estudiante, campo: Campo) {
  edicion.id = e.id;
  edicion.campo = campo;
  edicion.valor =
    campo === "codigo"
      ? e.codigo
      : campo === "correo"
      ? e.correo ?? ""
      : campo === "nombre"
      ? e.nombres
      : "";
  edicion.apellidos = e.apellidos;
  edicion.apodo = e.apodo;
}

const cerrar = () => {
  edicion.id = null;
  edicion.campo = null;
};

const MENSAJES: Record<Campo, string> = {
  codigo: "Código actualizado. Si ingresa con el código, debe usar el nuevo.",
  correo: "Correo actualizado. El estudiante debe ingresar con el correo nuevo.",
  nombre: "Datos personales actualizados.",
  clave: "Clave actualizada.",
};

const guardarEdicion = () =>
  intentar(async () => {
    const campo = edicion.campo!;
    const valor = campo === "clave" ? edicion.valor : edicion.valor.trim();
    const cambios =
      campo === "nombre"
        ? {
            nombres: valor,
            apellidos: edicion.apellidos.trim(),
            apodo: edicion.apodo.trim(),
          }
        : { [campo]: valor };
    await cambiarEstudiante(edicion.id!, cambios);
    cerrar();
  }, MENSAJES[edicion.campo!]);

const editando = (e: Estudiante, campo: Campo) =>
  edicion.id === e.id && edicion.campo === campo;

async function cambiarParalelo(e: Estudiante, evento: Event) {
  const destino = Number((evento.target as HTMLSelectElement).value);
  const mensaje =
    `¿Pasar a ${e.codigo} al paralelo "${grupoDe(destino)?.nombre}"? Sus entregas ` +
    "de este curso también se contarán en él.";
  if (!(await confirmar(mensaje, "Cambiar"))) {
    (evento.target as HTMLSelectElement).value = String(e.grupo_id);
    return;
  }
  intentar(
    () => cambiarMatricula(cursos.actual!, e.id, { grupo_id: destino }),
    "Paralelo actualizado."
  );
}

async function alternarRetiro(e: Estudiante) {
  if (
    e.matricula_activa &&
    !(await confirmar(
      `¿Retirar a ${e.codigo} del curso? Dejará de ver y entregar las prácticas, pero conserva su historial y puede seguir en otros cursos.`,
      "Retirar"
    ))
  )
    return;
  intentar(
    () => cambiarMatricula(cursos.actual!, e.id, { activa: !e.matricula_activa }),
    e.matricula_activa ? "Estudiante retirado del curso." : "Estudiante reincorporado."
  );
}

const nombreCompleto = (e: Estudiante) =>
  `${e.nombres} ${e.apellidos}`.trim() || "—";

onMounted(() => cargar().catch((e: Error) => (error.value = e.message)));
</script>

<template>
  <div>
    <SinCurso />
    <template v-if="cursos.actual !== null">
      <h1>Estudiantes</h1>
      <p class="nota">
        Curso: <strong>{{ cursoActual?.nombre }} · {{ cursoActual?.gestion }}</strong>
      </p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

      <GruposEditor :curso-id="cursos.actual" :grupos="grupos" @cambio="cargar" />
      <CodigosInscripcion
        :curso-id="cursos.actual"
        :grupos="grupos"
        @cambio="cargar"
      />

      <h2>Estudiantes inscritos</h2>
      <p v-if="estudiantes && hayEstudiantes" class="nota">
        {{ activos }} en el curso<template v-if="retirados">, {{ retirados }} retirados</template>.
        <span v-for="g in grupos" :key="g.id">
          Paralelo {{ g.nombre }}: {{ g.estudiantes }}.
        </span>
      </p>
      <p v-if="!estudiantes && !error">Cargando…</p>
      <p v-else-if="estudiantes && !hayEstudiantes">
        Todavía no hay estudiantes inscritos. Entrega el código de inscripción de
        un paralelo para que se registren.
      </p>
      <div v-else-if="estudiantes" class="tarjeta tabla">
        <table>
          <thead>
            <tr>
              <th>Código</th>
              <th>Nombre</th>
              <th>Correo</th>
              <th>Paralelo</th>
              <th>Estado</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in estudiantes" :key="e.id">
              <td>
                <form
                  v-if="editando(e, 'codigo')"
                  class="acciones"
                  @submit.prevent="guardarEdicion"
                >
                  <input
                    v-model="edicion.valor"
                    required
                    minlength="3"
                    maxlength="40"
                    autocomplete="off"
                    :aria-label="`Código nuevo de ${e.codigo}`"
                  />
                  <button>Guardar</button>
                  <button type="button" class="secundario" @click="cerrar">
                    Cancelar
                  </button>
                </form>
                <template v-else>{{ e.codigo }}</template>
              </td>
              <td>
                <form
                  v-if="editando(e, 'nombre')"
                  class="editar-nombre"
                  @submit.prevent="guardarEdicion"
                >
                  <input
                    v-model="edicion.valor"
                    required
                    maxlength="120"
                    placeholder="Nombres"
                    :aria-label="`Nombres de ${e.codigo}`"
                  />
                  <input
                    v-model="edicion.apellidos"
                    required
                    maxlength="120"
                    placeholder="Apellidos"
                    :aria-label="`Apellidos de ${e.codigo}`"
                  />
                  <input
                    v-model="edicion.apodo"
                    maxlength="40"
                    placeholder="Apodo (opcional)"
                    :aria-label="`Apodo de ${e.codigo}`"
                  />
                  <div class="acciones">
                    <button>Guardar</button>
                    <button type="button" class="secundario" @click="cerrar">
                      Cancelar
                    </button>
                  </div>
                </form>
                <template v-else>
                  {{ nombreCompleto(e) }}
                  <span v-if="e.apodo" class="nota">«{{ e.apodo }}»</span>
                </template>
              </td>
              <td class="correo">
                <form
                  v-if="editando(e, 'correo')"
                  class="acciones"
                  @submit.prevent="guardarEdicion"
                >
                  <input
                    v-model="edicion.valor"
                    type="email"
                    required
                    maxlength="120"
                    autocomplete="off"
                    :aria-label="`Correo nuevo de ${e.codigo}`"
                  />
                  <button>Guardar</button>
                  <button type="button" class="secundario" @click="cerrar">
                    Cancelar
                  </button>
                </form>
                <template v-else>{{ e.correo ?? "—" }}</template>
              </td>
              <td>
                <select
                  :value="e.grupo_id"
                  :aria-label="`Paralelo de ${e.codigo}`"
                  @change="cambiarParalelo(e, $event)"
                >
                  <option v-for="g in grupos" :key="g.id" :value="g.id">
                    {{ g.nombre }}
                  </option>
                </select>
              </td>
              <td>{{ e.matricula_activa ? "En el curso" : "Retirado" }}</td>
              <td>
                <form
                  v-if="editando(e, 'clave')"
                  class="acciones"
                  @submit.prevent="guardarEdicion"
                >
                  <input
                    v-model="edicion.valor"
                    type="password"
                    required
                    minlength="8"
                    maxlength="100"
                    autocomplete="new-password"
                    placeholder="Clave nueva"
                    :aria-label="`Clave nueva de ${e.codigo}`"
                  />
                  <button>Guardar</button>
                  <button type="button" class="secundario" @click="cerrar">
                    Cancelar
                  </button>
                </form>
                <div v-else class="acciones">
                  <RouterLink :to="`/docente/entregas?usuario_id=${e.id}`">
                    Entregas
                  </RouterLink>
                  <button class="secundario" @click="abrir(e, 'codigo')">
                    Cambiar código
                  </button>
                  <button
                    v-if="e.correo"
                    class="secundario"
                    @click="abrir(e, 'nombre')"
                  >
                    Editar nombre
                  </button>
                  <button
                    v-if="e.correo"
                    class="secundario"
                    @click="abrir(e, 'correo')"
                  >
                    Cambiar correo
                  </button>
                  <button class="secundario" @click="abrir(e, 'clave')">
                    Cambiar clave
                  </button>
                  <button class="secundario" @click="alternarRetiro(e)">
                    {{ e.matricula_activa ? "Retirar" : "Reincorporar" }}
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <details class="tarjeta">
        <summary><strong>Registrar estudiante manualmente</strong></summary>
        <form @submit.prevent="guardarEstudiante">
        <p class="nota">
          Solo si no puede registrarse por sí mismo. Usa un código anónimo, sin
          nombre ni registro universitario; no tendrá correo ni nombre.
        </p>
        <div class="fila">
          <label>
            Código
            <input
              v-model="nuevo.codigo"
              required
              minlength="3"
              maxlength="40"
              autocomplete="off"
            />
          </label>
          <label>
            Clave inicial
            <input
              v-model="nuevo.clave"
              type="password"
              required
              minlength="8"
              maxlength="100"
              autocomplete="new-password"
            />
          </label>
          <label>
            Paralelo
            <select v-model="nuevo.grupo_id" required>
              <option :value="null" disabled>Elige un paralelo</option>
              <option v-for="g in grupos" :key="g.id" :value="g.id">
                {{ g.nombre }}
              </option>
            </select>
          </label>
        </div>
        <button>Registrar</button>
        </form>
      </details>
    </template>
  </div>
</template>
