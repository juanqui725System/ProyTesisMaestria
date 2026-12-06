<script setup lang="ts">
import { onMounted, ref } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { inicio } from "../router/rutas";
import { obtenerConsentimiento, registrarse } from "../services/acceso";
import type { Consentimiento } from "../types";

const router = useRouter();
const correo = ref("");
const nombres = ref("");
const apellidos = ref("");
const apodo = ref("");
const clave = ref("");
const verClave = ref(false);
// El docente puede compartir un enlace con el código ya escrito.
const codigo = ref(String(useRoute().query.codigo ?? ""));
const acepta = ref(false);
const consentimiento = ref<Consentimiento | null>(null);
const error = ref("");
const cargando = ref(false);

onMounted(async () => {
  try {
    consentimiento.value = await obtenerConsentimiento();
  } catch (e) {
    error.value = (e as Error).message;
  }
});

async function enviar() {
  if (!consentimiento.value) return;
  error.value = "";
  verClave.value = false;
  cargando.value = true;
  try {
    await registrarse({
      correo: correo.value.trim(),
      nombres: nombres.value.trim(),
      apellidos: apellidos.value.trim(),
      apodo: apodo.value.trim(),
      clave: clave.value,
      codigo_inscripcion: codigo.value.trim(),
      consentimiento: acepta.value,
      version_consentimiento: consentimiento.value.version,
    });
    router.push(inicio());
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    cargando.value = false;
  }
}
</script>

<template>
  <div>
    <form class="tarjeta ingreso registro" @submit.prevent="enviar">
      <h1>Crear cuenta</h1>
      <label>
        Nombres
        <input
          v-model="nombres"
          required
          maxlength="120"
          autocomplete="given-name"
        />
      </label>
      <label>
        Apellidos
        <input
          v-model="apellidos"
          required
          maxlength="120"
          autocomplete="family-name"
        />
      </label>
      <label>
        Apodo (opcional)
        <input v-model="apodo" maxlength="40" autocomplete="nickname" />
        <span class="nota">Es el nombre que verás en tu pantalla.</span>
      </label>
      <label>
        Correo electrónico
        <input
          v-model="correo"
          type="email"
          required
          maxlength="120"
          autocomplete="email"
        />
      </label>
      <label>
        Clave (mínimo 8 caracteres)
        <input
          v-model="clave"
          :type="verClave ? 'text' : 'password'"
          required
          minlength="8"
          maxlength="100"
          autocomplete="new-password"
          autocapitalize="off"
          spellcheck="false"
        />
      </label>
      <label class="casilla">
        <input v-model="verClave" type="checkbox" />
        Mostrar contraseña
      </label>
      <label>
        Código de inscripción
        <input
          v-model="codigo"
          required
          maxlength="30"
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
        />
        <span class="nota">Te lo da tu docente en clase.</span>
      </label>

      <section v-if="consentimiento" class="consentimiento">
        <h2>Consentimiento informado</h2>
        <p class="texto">{{ consentimiento.texto }}</p>
      </section>
      <label class="casilla">
        <input v-model="acepta" type="checkbox" required />
        He leído y acepto participar
      </label>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <button :disabled="cargando || !consentimiento">
        {{ cargando ? "Creando…" : "Crear cuenta" }}
      </button>
      <p class="nota">
        ¿Ya tienes cuenta? <RouterLink to="/ingreso">Ingresar</RouterLink>
      </p>
    </form>
  </div>
</template>
