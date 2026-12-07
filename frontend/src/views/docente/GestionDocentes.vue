<script setup lang="ts">
import { confirmar } from "../../utils/dialogos";
import { onMounted, reactive, ref } from "vue";
import {
  cambiarDocente,
  crearDocente,
  listarDocentes,
} from "../../services/cursos";
import { estado } from "../../store/sesion";
import type { CuentaDocente } from "../../types";

const docentes = ref<CuentaDocente[] | null>(null);
const error = ref("");
const aviso = ref("");
const nuevo = reactive({
  correo: "",
  nombres: "",
  apellidos: "",
  clave: "",
  administrador: false,
});
const cambioClave = reactive({ id: null as number | null, clave: "" });

async function cargar() {
  docentes.value = await listarDocentes();
}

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

const crear = () =>
  intentar(async () => {
    await crearDocente({
      ...nuevo,
      correo: nuevo.correo.trim(),
      nombres: nuevo.nombres.trim(),
      apellidos: nuevo.apellidos.trim(),
    });
    Object.assign(nuevo, {
      correo: "",
      nombres: "",
      apellidos: "",
      clave: "",
      administrador: false,
    });
  }, "Docente creado. Ingresa con su correo y la clave inicial.");

const guardarClave = () =>
  intentar(async () => {
    await cambiarDocente(cambioClave.id!, { clave: cambioClave.clave });
    cambioClave.id = null;
  }, "Clave actualizada.");

async function alternar(d: CuentaDocente, campo: "activo" | "administrador") {
  const accion = campo === "activo" ? (d.activo ? "Bloquear" : "Desbloquear")
    : d.administrador ? "Quitar permisos de administrador a" : "Hacer administrador a";
  if (!(await confirmar(`¿${accion} ${d.nombre}?`))) return;
  intentar(() => cambiarDocente(d.id, { [campo]: !d[campo] }), "Cambio guardado.");
}

const soyYo = (d: CuentaDocente) => d.codigo === estado.sesion?.codigo;

onMounted(() => cargar().catch((e: Error) => (error.value = e.message)));
</script>

<template>
  <div>
    <h1>Docentes</h1>
    <p class="nota">
      Aquí creas las cuentas de los docentes. Cada docente ve solo los cursos en
      que está agregado. Un administrador además crea docentes y ve todos los
      cursos.
    </p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="aviso" class="exito" role="status">{{ aviso }}</p>

    <form class="tarjeta" @submit.prevent="crear">
      <h2>Nuevo docente</h2>
      <div class="fila">
        <label>
          Nombres
          <input v-model="nuevo.nombres" required maxlength="120" />
        </label>
        <label>
          Apellidos
          <input v-model="nuevo.apellidos" required maxlength="120" />
        </label>
        <label>
          Correo
          <input
            v-model="nuevo.correo"
            type="email"
            required
            maxlength="120"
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
      </div>
      <label class="casilla">
        <input v-model="nuevo.administrador" type="checkbox" />
        Es administrador
      </label>
      <button>Crear docente</button>
    </form>

    <p v-if="!docentes && !error">Cargando…</p>
    <div v-else-if="docentes" class="tarjeta tabla">
      <table>
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Correo</th>
            <th>Rol</th>
            <th class="numero">Cursos</th>
            <th>Estado</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in docentes" :key="d.id">
            <td>{{ d.nombre }}</td>
            <td class="correo">{{ d.correo ?? d.codigo }}</td>
            <td>{{ d.administrador ? "Administrador" : "Docente" }}</td>
            <td class="numero">{{ d.cursos }}</td>
            <td>{{ d.activo ? "Activo" : "Bloqueado" }}</td>
            <td>
              <form
                v-if="cambioClave.id === d.id"
                class="acciones"
                @submit.prevent="guardarClave"
              >
                <input
                  v-model="cambioClave.clave"
                  type="password"
                  required
                  minlength="8"
                  maxlength="100"
                  autocomplete="new-password"
                  placeholder="Clave nueva"
                  :aria-label="`Clave nueva de ${d.nombre}`"
                />
                <button>Guardar</button>
                <button
                  type="button"
                  class="secundario"
                  @click="cambioClave.id = null"
                >
                  Cancelar
                </button>
              </form>
              <div v-else class="acciones">
                <button
                  class="secundario"
                  @click="Object.assign(cambioClave, { id: d.id, clave: '' })"
                >
                  Cambiar clave
                </button>
                <button
                  class="secundario"
                  :disabled="soyYo(d)"
                  :title="soyYo(d) ? 'No puedes cambiar tu propio rol.' : undefined"
                  @click="alternar(d, 'administrador')"
                >
                  {{ d.administrador ? "Quitar administrador" : "Hacer administrador" }}
                </button>
                <button
                  class="secundario"
                  :disabled="soyYo(d)"
                  :title="soyYo(d) ? 'No puedes bloquear tu propia cuenta.' : undefined"
                  @click="alternar(d, 'activo')"
                >
                  {{ d.activo ? "Bloquear" : "Desbloquear" }}
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
