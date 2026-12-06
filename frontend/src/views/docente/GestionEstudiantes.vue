<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { RouterLink } from "vue-router";
import CodigosInscripcion from "../../components/docente/CodigosInscripcion.vue";
import GruposEditor from "../../components/docente/GruposEditor.vue";
import {
  cambiarUsuario,
  crearUsuario,
  listarGrupos,
  listarUsuarios,
} from "../../services/usuarios";
import type { Grupo, Usuario } from "../../types";

type Campo = "codigo" | "correo" | "clave";

const grupos = ref<Grupo[]>([]);
const usuarios = ref<Usuario[] | null>(null);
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
});

const estudiantes = computed(
  () => usuarios.value?.filter((u) => u.rol === "estudiante") ?? []
);

async function cargar() {
  [grupos.value, usuarios.value] = await Promise.all([
    listarGrupos(),
    listarUsuarios(),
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
    await crearUsuario({
      ...nuevo,
      codigo: nuevo.codigo.trim(),
      rol: "estudiante",
    });
    nuevo.codigo = "";
    nuevo.clave = "";
  }, "Estudiante registrado.");

function abrir(usuario: Usuario, campo: Campo) {
  edicion.id = usuario.id;
  edicion.campo = campo;
  edicion.valor =
    campo === "codigo"
      ? usuario.codigo
      : campo === "correo"
      ? usuario.correo ?? ""
      : "";
}

const cerrar = () => {
  edicion.id = null;
  edicion.campo = null;
};

const MENSAJES: Record<Campo, string> = {
  codigo: "Código actualizado. Si ingresa con el código, debe usar el nuevo.",
  correo: "Correo actualizado. El estudiante debe ingresar con el correo nuevo.",
  clave: "Clave actualizada.",
};

const guardarEdicion = () =>
  intentar(async () => {
    const campo = edicion.campo!;
    const valor = campo === "clave" ? edicion.valor : edicion.valor.trim();
    await cambiarUsuario(edicion.id!, { [campo]: valor });
    cerrar();
  }, MENSAJES[edicion.campo!]);

const editando = (usuario: Usuario, campo: Campo) =>
  edicion.id === usuario.id && edicion.campo === campo;

function cambiarGrupo(usuario: Usuario, evento: Event) {
  const valor = (evento.target as HTMLSelectElement).value;
  const grupo_id = valor ? Number(valor) : null;
  const mensaje =
    `¿Cambiar el grupo de ${usuario.codigo}? Sus entregas anteriores ` +
    "también se contarán en el grupo nuevo.";
  if (!confirm(mensaje)) {
    (evento.target as HTMLSelectElement).value = String(usuario.grupo_id ?? "");
    return;
  }
  intentar(
    () => cambiarUsuario(usuario.id, { grupo_id }),
    "Grupo actualizado."
  );
}

function alternarBloqueo(usuario: Usuario) {
  if (
    usuario.activo &&
    !confirm(
      `¿Bloquear a ${usuario.codigo}? No podrá ingresar, pero conserva su historial.`
    )
  )
    return;
  intentar(
    () => cambiarUsuario(usuario.id, { activo: !usuario.activo }),
    usuario.activo ? "Cuenta bloqueada." : "Cuenta desbloqueada."
  );
}

onMounted(() => cargar().catch((e: Error) => (error.value = e.message)));
</script>

<template>
  <div>
    <h1>Estudiantes</h1>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <GruposEditor :grupos="grupos" @cambio="cargar" />
    <CodigosInscripcion :grupos="grupos" @cambio="cargar" />

    <form class="tarjeta" @submit.prevent="guardarEstudiante">
      <h2>Registrar estudiante manualmente</h2>
      <p class="nota">
        Solo si no puede registrarse por sí mismo. Usa un código anónimo, sin
        nombre ni registro universitario; no tendrá correo.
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
          Grupo
          <select v-model="nuevo.grupo_id">
            <option :value="null">Sin grupo</option>
            <option v-for="g in grupos" :key="g.id" :value="g.id">
              {{ g.nombre }}
            </option>
          </select>
        </label>
      </div>
      <button>Registrar</button>
    </form>

    <p v-if="!usuarios && !error">Cargando…</p>
    <p v-else-if="usuarios && !estudiantes.length">
      Todavía no hay estudiantes.
    </p>
    <div v-else-if="usuarios" class="tarjeta tabla">
      <table>
        <thead>
          <tr>
            <th>Código</th>
            <th>Correo</th>
            <th>Grupo</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="usuario in estudiantes" :key="usuario.id">
            <td>
              <form
                v-if="editando(usuario, 'codigo')"
                class="acciones"
                @submit.prevent="guardarEdicion"
              >
                <input
                  v-model="edicion.valor"
                  required
                  minlength="3"
                  maxlength="40"
                  autocomplete="off"
                  :aria-label="`Código nuevo de ${usuario.codigo}`"
                />
                <button>Guardar</button>
                <button type="button" class="secundario" @click="cerrar">
                  Cancelar
                </button>
              </form>
              <template v-else>{{ usuario.codigo }}</template>
            </td>
            <td class="correo">
              <form
                v-if="editando(usuario, 'correo')"
                class="acciones"
                @submit.prevent="guardarEdicion"
              >
                <input
                  v-model="edicion.valor"
                  type="email"
                  required
                  maxlength="120"
                  autocomplete="off"
                  :aria-label="`Correo nuevo de ${usuario.codigo}`"
                />
                <button>Guardar</button>
                <button type="button" class="secundario" @click="cerrar">
                  Cancelar
                </button>
              </form>
              <template v-else>{{ usuario.correo ?? "—" }}</template>
            </td>
            <td>
              <select
                :value="usuario.grupo_id ?? ''"
                :aria-label="`Grupo de ${usuario.codigo}`"
                @change="cambiarGrupo(usuario, $event)"
              >
                <option value="">Sin grupo</option>
                <option v-for="g in grupos" :key="g.id" :value="g.id">
                  {{ g.nombre }}
                </option>
              </select>
            </td>
            <td>{{ usuario.activo ? "Activa" : "Bloqueada" }}</td>
            <td>
              <form
                v-if="editando(usuario, 'clave')"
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
                  :aria-label="`Clave nueva de ${usuario.codigo}`"
                />
                <button>Guardar</button>
                <button type="button" class="secundario" @click="cerrar">
                  Cancelar
                </button>
              </form>
              <div v-else class="acciones">
                <RouterLink :to="`/docente/entregas?usuario_id=${usuario.id}`">
                  Entregas
                </RouterLink>
                <button class="secundario" @click="abrir(usuario, 'codigo')">
                  Cambiar código
                </button>
                <button
                  v-if="usuario.correo"
                  class="secundario"
                  @click="abrir(usuario, 'correo')"
                >
                  Cambiar correo
                </button>
                <button class="secundario" @click="abrir(usuario, 'clave')">
                  Cambiar clave
                </button>
                <button class="secundario" @click="alternarBloqueo(usuario)">
                  {{ usuario.activo ? "Bloquear" : "Desbloquear" }}
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
