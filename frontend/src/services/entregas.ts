import type { Entrega, FiltrosEntregas, ResumenEntrega } from '../types'
import { pedir } from './http'

export function listarEntregas(filtros: FiltrosEntregas = {}) {
  const consulta = new URLSearchParams()
  for (const [campo, valor] of Object.entries(filtros)) {
    if (valor !== undefined) consulta.set(campo, String(valor))
  }
  return pedir<ResumenEntrega[]>(`/entregas?${consulta}`)
}

export const obtenerEntrega = (id: number) => pedir<Entrega>(`/entregas/${id}`)

export const enviarEntrega = (practica_id: number, codigo: string) =>
  pedir<ResumenEntrega>('/entregas', { practica_id, codigo })

export const reevaluarEntrega = (id: number) =>
  pedir<void>(`/entregas/${id}/reevaluar`, undefined, 'POST')
