import type { Entrega, FiltrosEntregas, NotaEntrega, ResumenEntrega } from '../types'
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

/** Guarda la nota del docente; null la borra. Devuelve la nota con la del sistema. */
export const ponerNota = (id: number, nota: number | null) =>
  pedir<NotaEntrega>(`/entregas/${id}/nota`, { nota }, 'PUT')
