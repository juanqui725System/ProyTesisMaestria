import type { DatosPractica, Practica, ResumenPractica } from '../types'
import { pedir } from './http'

/** Las del curso indicado; sin curso, las de todos los del usuario. */
export const listarPracticas = (curso_id?: number) =>
  pedir<ResumenPractica[]>(
    curso_id === undefined ? '/practicas' : `/practicas?curso_id=${curso_id}`,
  )

export const obtenerPractica = (id: number) => pedir<Practica>(`/practicas/${id}`)

export const crearPractica = (datos: DatosPractica) =>
  pedir<{ id: number }>('/practicas', datos)

export const cambiarPractica = (id: number, datos: DatosPractica) =>
  pedir<void>(`/practicas/${id}`, datos, 'PUT')

export const eliminarPractica = (id: number) =>
  pedir<void>(`/practicas/${id}`, undefined, 'DELETE')
