/** Llamada común a la API: ficha de acceso y mensajes de error. */

import { estado } from '../store/sesion'

export async function pedir<T>(
  ruta: string,
  cuerpo?: unknown,
  metodo?: string,
): Promise<T> {
  const cabeceras: Record<string, string> = {}
  if (estado.sesion) cabeceras.Authorization = `Bearer ${estado.sesion.ficha}`
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json'

  let respuesta: Response
  try {
    respuesta = await fetch(`/api${ruta}`, {
      method: metodo ?? (cuerpo === undefined ? 'GET' : 'POST'),
      headers: cabeceras,
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
    })
  } catch {
    throw new Error('No hay conexión con el servidor.')
  }

  // El servidor intermedio responde así cuando la API está apagada.
  if ([502, 503, 504].includes(respuesta.status)) {
    throw new Error('La API no responde. Comprueba que esté encendida.')
  }

  if (respuesta.status === 401 && estado.sesion) {
    estado.sesion = null // la sesión venció; App.vue vuelve al ingreso
    throw new Error('Tu sesión venció. Ingresa otra vez.')
  }
  if (!respuesta.ok) {
    const datos = await respuesta.json().catch(() => null)
    throw new Error(
      typeof datos?.detail === 'string'
        ? datos.detail
        : `No se pudo completar la operación (${respuesta.status}).`,
    )
  }
  // 204: respuesta sin contenido.
  return respuesta.status === 204 ? (undefined as T) : respuesta.json()
}
