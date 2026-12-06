import type { Curso, CuentaDocente } from '../types'
import { pedir } from './http'

export const listarCursos = () => pedir<Curso[]>('/cursos')

export const crearCurso = (datos: { nombre: string; gestion: string }) =>
  pedir<Curso>('/cursos', datos)

export const cambiarCurso = (
  id: number,
  cambios: {
    nombre?: string
    gestion?: string
    activo?: boolean
    mostrar_nombres?: boolean
  },
) => pedir<void>(`/cursos/${id}`, cambios, 'PATCH')

/** Se agrega por correo o por código. `grupos` null: dicta todos los paralelos. */
export const agregarDocente = (
  curso_id: number,
  usuario: string,
  grupos: number[] | null,
) => pedir<void>(`/cursos/${curso_id}/docentes`, { usuario, grupos })

export const cambiarParalelosDocente = (
  curso_id: number,
  usuario_id: number,
  grupos: number[] | null,
) => pedir<void>(`/cursos/${curso_id}/docentes/${usuario_id}`, { grupos }, 'PUT')

export const quitarDocente = (curso_id: number, usuario_id: number) =>
  pedir<void>(`/cursos/${curso_id}/docentes/${usuario_id}`, undefined, 'DELETE')

// Solo para administradores.
export const listarDocentes = () => pedir<CuentaDocente[]>('/docentes')

export const crearDocente = (datos: {
  correo: string
  nombres: string
  apellidos: string
  clave: string
  administrador: boolean
}) => pedir<CuentaDocente>('/docentes', datos)

export const cambiarDocente = (
  id: number,
  cambios: { clave?: string; activo?: boolean; administrador?: boolean },
) => pedir<void>(`/docentes/${id}`, cambios, 'PATCH')
