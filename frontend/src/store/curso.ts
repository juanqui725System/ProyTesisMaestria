import { computed, reactive, watch } from 'vue'
import { listarCursos } from '../services/cursos'
import type { Curso } from '../types'
import { estado } from './sesion'

/** El curso con el que trabaja el docente. Se recuerda entre visitas. */
export const cursos = reactive<{
  lista: Curso[]
  actual: number | null
  cargado: boolean
}>({ lista: [], actual: null, cargado: false })

const clave = () => `curso:${estado.sesion?.codigo}`

function recordado(): number | null {
  try {
    return Number(localStorage.getItem(clave())) || null
  } catch {
    return null
  }
}

/** Carga los cursos del docente y elige uno si el recordado ya no existe. */
export async function cargarCursos() {
  const lista = await listarCursos()
  cursos.lista = lista
  const activos = lista.filter((c) => c.activo)
  const deseado = cursos.actual ?? recordado()
  cursos.actual = activos.find((c) => c.id === deseado)?.id ?? activos[0]?.id ?? null
  cursos.cargado = true
}

export function elegirCurso(id: number) {
  cursos.actual = id
  try {
    localStorage.setItem(clave(), String(id))
  } catch {
    /* sin almacenamiento: solo se pierde la preferencia */
  }
}

export const cursoActual = computed(
  () => cursos.lista.find((c) => c.id === cursos.actual) ?? null,
)

// Al cerrar sesión se limpia: otro docente no hereda el curso.
watch(
  () => estado.sesion,
  (sesion) => {
    if (!sesion) {
      cursos.lista = []
      cursos.actual = null
      cursos.cargado = false
    }
  },
)
