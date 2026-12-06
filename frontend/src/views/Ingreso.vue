<script setup lang="ts">
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { inicio } from '../router/rutas'
import { ingresar as iniciarSesion } from '../services/acceso'

const router = useRouter()
const codigo = ref('')
const clave = ref('')
const verClave = ref(false)
const error = ref('')
const cargando = ref(false)

async function ingresar() {
  error.value = ''
  verClave.value = false // no queda a la vista en equipos compartidos
  cargando.value = true
  try {
    await iniciarSesion(codigo.value.trim(), clave.value)
    router.push(inicio())
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <form class="tarjeta ingreso" @submit.prevent="ingresar">
    <h1>Evaluador de prácticas</h1>
    <label>
      Correo o código
      <input v-model="codigo" required maxlength="120" autocomplete="username"
             autocapitalize="off" spellcheck="false" />
    </label>
    <label>
      Clave
      <input v-model="clave" :type="verClave ? 'text' : 'password'" required
             maxlength="100" autocomplete="current-password"
             autocapitalize="off" spellcheck="false" />
    </label>
    <label class="casilla">
      <input v-model="verClave" type="checkbox" />
      Mostrar contraseña
    </label>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button :disabled="cargando">{{ cargando ? 'Ingresando…' : 'Ingresar' }}</button>
    <p class="nota">
      ¿Eres estudiante y no tienes cuenta?
      <RouterLink to="/registro">Regístrate</RouterLink> con el código de tu docente.
    </p>
  </form>
</template>
