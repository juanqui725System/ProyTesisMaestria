import Swal from 'sweetalert2'

/** Pregunta de confirmación con el estilo de la aplicación. */
export async function confirmar(
  texto: string,
  confirmarTexto = 'Aceptar',
): Promise<boolean> {
  const r = await Swal.fire({
    text: texto,
    icon: 'question',
    showCancelButton: true,
    confirmButtonText: confirmarTexto,
    cancelButtonText: 'Cancelar',
    confirmButtonColor: '#9b2226',
    cancelButtonColor: '#5c6475',
    reverseButtons: true,
    focusCancel: true,
  })
  return r.isConfirmed
}
