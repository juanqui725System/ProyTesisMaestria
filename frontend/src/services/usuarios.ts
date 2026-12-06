import type { Estudiante, Grupo, TipoGrupo } from '../types'
import { pedir } from './http'

/** Paralelos de un curso. */
export const listarGrupos = (curso_id: number) =>
  pedir<Grupo[]>(`/grupos?curso_id=${curso_id}`)

export const crearGrupo = (datos: {
  curso_id: number
  nombre: string
  tipo: TipoGrupo
}) => pedir<{ id: number }>('/grupos', datos)

export const editarGrupo = (
  id: number,
  cambios: { nombre?: string; tipo?: TipoGrupo },
) => pedir<void>(`/grupos/${id}`, cambios, 'PATCH')

export const eliminarGrupo = (id: number) =>
  pedir<void>(`/grupos/${id}`, undefined, 'DELETE')

export const listarEstudiantes = (curso_id: number) =>
  pedir<Estudiante[]>(`/estudiantes?curso_id=${curso_id}`)

/** Cuenta sin correo, creada por el docente. */
export const crearEstudiante = (datos: {
  grupo_id: number
  codigo: string
  clave: string
}) => pedir<{ id: number }>('/estudiantes', datos)

export const cambiarEstudiante = (
  id: number,
  cambios: {
    codigo?: string
    correo?: string
    nombres?: string
    apellidos?: string
    apodo?: string
    clave?: string
  },
) => pedir<void>(`/estudiantes/${id}`, cambios, 'PATCH')

/** Mueve al estudiante de paralelo o lo retira o reincorpora al curso. */
export const cambiarMatricula = (
  curso_id: number,
  usuario_id: number,
  cambios: { grupo_id?: number; activa?: boolean },
) => pedir<void>(`/cursos/${curso_id}/estudiantes/${usuario_id}`, cambios, 'PUT')
