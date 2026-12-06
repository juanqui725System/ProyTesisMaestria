import type { DatosPractica, Practica, ResumenPractica } from '../types'
import { pedir } from './http'

export const listarPracticas = () => pedir<ResumenPractica[]>('/practicas')

export const obtenerPractica = (id: number) => pedir<Practica>(`/practicas/${id}`)

export const crearPractica = (datos: DatosPractica) =>
  pedir<{ id: number }>('/practicas', datos)

export const cambiarPractica = (id: number, datos: DatosPractica) =>
  pedir<void>(`/practicas/${id}`, datos, 'PUT')

export const eliminarPractica = (id: number) =>
  pedir<void>(`/practicas/${id}`, undefined, 'DELETE')
