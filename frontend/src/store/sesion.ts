import { reactive, watch } from 'vue'
import type { Sesion } from '../types'

const CLAVE = 'sesion'

function leer(): Sesion | null {
  try {
    return JSON.parse(sessionStorage.getItem(CLAVE) ?? 'null')
  } catch {
    return null
  }
}

// sessionStorage: la sesión se borra al cerrar la pestaña (equipos compartidos).
export const estado = reactive<{ sesion: Sesion | null }>({ sesion: leer() })

watch(
  () => estado.sesion,
  (sesion) => {
    if (sesion) sessionStorage.setItem(CLAVE, JSON.stringify(sesion))
    else sessionStorage.clear() // también borra los borradores de código
  },
)
