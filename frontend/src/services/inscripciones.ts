import type { Inscripcion } from '../types'
import { pedir } from './http'

export const listarInscripciones = (curso_id: number) =>
  pedir<Inscripcion[]>(`/inscripciones?curso_id=${curso_id}`)

export const crearInscripcion = (grupo_id: number, vence: string | null) =>
  pedir<Inscripcion>('/inscripciones', { grupo_id, vence })

export const eliminarInscripcion = (id: number) =>
  pedir<void>(`/inscripciones/${id}`, undefined, 'DELETE')

export const cambiarInscripcion = (
  id: number,
  cambios: { activo?: boolean; vence?: string | null },
) => pedir<void>(`/inscripciones/${id}`, cambios, 'PATCH')
