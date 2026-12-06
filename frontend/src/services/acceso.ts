import { estado } from '../store/sesion'
import type { Consentimiento, DatosRegistro, Sesion } from '../types'
import { pedir } from './http'

/** Se ingresa con el correo o con el código anónimo. */
export async function ingresar(entrada: string, clave: string) {
  estado.sesion = await pedir<Sesion>('/acceso', { codigo: entrada, clave })
}

export async function registrarse(datos: DatosRegistro) {
  estado.sesion = await pedir<Sesion>('/registro', datos)
}

export const obtenerConsentimiento = () => pedir<Consentimiento>('/consentimiento')

export async function salir() {
  // Aunque el servidor no responda, la sesión se cierra en este equipo.
  await pedir<void>('/salir', undefined, 'POST').catch(() => {})
  estado.sesion = null
}
