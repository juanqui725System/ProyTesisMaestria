import type { Revision } from '../types'
import { pedir } from './http'

export const pedirRetroalimentacion = (entrega: number) =>
  pedir<void>(`/entregas/${entrega}/retroalimentacion`, undefined, 'POST')

export const guardarRevision = (id: number, revision: Revision) =>
  pedir<void>(`/retroalimentaciones/${id}`, revision, 'PUT')
