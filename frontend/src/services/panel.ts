import type { FiltrosPanel, MiPanel, Panel } from '../types'
import { pedir } from './http'

export const obtenerMiPanel = () => pedir<MiPanel>('/mi-panel')

export function obtenerPanel(filtros: FiltrosPanel = {}) {
  const consulta = new URLSearchParams()
  for (const [campo, valor] of Object.entries(filtros)) {
    // Un campo de fecha vacío llega como texto vacío: no se envía.
    if (valor !== undefined && valor !== '') consulta.set(campo, String(valor))
  }
  return pedir<Panel>(`/panel?${consulta}`)
}
