import type { Grupo, Rol, TipoGrupo, Usuario } from '../types'
import { pedir } from './http'

export const listarGrupos = () => pedir<Grupo[]>('/grupos')

export const crearGrupo = (datos: { nombre: string; tipo: TipoGrupo }) =>
  pedir<{ id: number }>('/grupos', datos)

export const editarGrupo = (
  id: number,
  cambios: { nombre?: string; tipo?: TipoGrupo },
) => pedir<void>(`/grupos/${id}`, cambios, 'PATCH')

export const eliminarGrupo = (id: number) =>
  pedir<void>(`/grupos/${id}`, undefined, 'DELETE')

export const listarUsuarios = () => pedir<Usuario[]>('/usuarios')

export const crearUsuario = (datos: {
  codigo: string
  clave: string
  rol: Rol
  grupo_id: number | null
}) => pedir<{ id: number }>('/usuarios', datos)

export const cambiarUsuario = (
  id: number,
  cambios: {
    codigo?: string
    correo?: string
    clave?: string
    grupo_id?: number | null
    activo?: boolean
  },
) => pedir<void>(`/usuarios/${id}`, cambios, 'PATCH')
