import { estado } from '../store/sesion'

export type Archivo = 'entregas' | 'estudiantes'
/** excel: punto y coma y decimales con coma. estandar: coma y punto (SPSS, R). */
export type Formato = 'excel' | 'estandar'

/** Descarga un CSV del curso. Hace falta la ficha de acceso, por eso no es un enlace. */
export async function descargar(
  archivo: Archivo,
  curso_id: number,
  formato: Formato,
): Promise<void> {
  let respuesta: Response
  try {
    respuesta = await fetch(`/api/exportar/${archivo}?curso_id=${curso_id}&formato=${formato}`, {
      headers: estado.sesion ? { Authorization: `Bearer ${estado.sesion.ficha}` } : {},
    })
  } catch {
    throw new Error('No hay conexión con el servidor.')
  }
  if (!respuesta.ok) {
    const datos = await respuesta.json().catch(() => null)
    throw new Error(
      typeof datos?.detail === 'string'
        ? datos.detail
        : `No se pudo descargar (${respuesta.status}).`,
    )
  }
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(await respuesta.blob())
  enlace.download = `${archivo}-curso-${curso_id}.csv`
  enlace.click()
  URL.revokeObjectURL(enlace.href)
}
