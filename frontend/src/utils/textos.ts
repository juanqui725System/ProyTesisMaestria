export const ESTADOS: Record<string, string> = {
  pendiente: 'En espera',
  en_proceso: 'Evaluando',
  evaluada: 'Evaluada',
  no_compila: 'No compila',
  error_sistema: 'Error del sistema',
}

export const VEREDICTOS: Record<string, string> = {
  correcto: 'Correcto',
  salida_incorrecta: 'Salida incorrecta',
  error_de_ejecucion: 'Error de ejecución',
  tiempo_agotado: 'Tiempo agotado',
  salida_excesiva: 'Salida excesiva',
}

export const ESTADOS_RETRO: Record<string, string> = {
  borrador: 'Por revisar',
  publicada: 'Publicada',
  pendiente: 'En cola',
  generando: 'Generando',
  fallo: 'Falló',
}

export const TIPOS_OBSERVACION: Record<string, string> = {
  compilacion: 'Compilación',
  error_logico: 'Error de lógica',
  ejecucion: 'Ejecución',
  calidad: 'Calidad del código',
  buena_practica: 'Buena práctica',
}

export const SEVERIDADES: Record<string, string> = {
  error: 'Error',
  warning: 'Advertencia',
  style: 'Estilo',
  performance: 'Rendimiento',
  portability: 'Portabilidad',
}

/** Explicación de las reglas de Cppcheck más habituales en un curso inicial. */
export const REGLAS: Record<string, string> = {
  arrayIndexOutOfBounds: 'Acceso fuera de los límites de un arreglo',
  containerOutOfBounds: 'Acceso fuera de los límites de un contenedor',
  uninitvar: 'Variable usada sin darle un valor inicial',
  uninitMemberVar: 'Atributo sin valor inicial en el constructor',
  unusedVariable: 'Variable declarada que no se usa',
  unreadVariable: 'Valor asignado que nunca se usa',
  unassignedVariable: 'Variable a la que no se asigna ningún valor',
  redundantAssignment: 'Asignación que se reemplaza antes de usarse',
  variableScope: 'La variable podría declararse en un bloque más interno',
  shadowVariable: 'Una variable oculta a otra con el mismo nombre',
  constVariable: 'La variable podría declararse constante',
  constParameter: 'El parámetro podría declararse constante',
  constVariableReference: 'La referencia podría declararse constante',
  constParameterReference: 'El parámetro por referencia podría ser constante',
  passedByValue: 'Convendría pasar el parámetro por referencia constante',
  knownConditionTrueFalse: 'Condición que siempre da el mismo resultado',
  duplicateCondition: 'Condición repetida',
  zerodiv: 'División entre cero',
  memleak: 'Memoria reservada que no se libera',
  nullPointer: 'Uso de un puntero nulo',
  missingReturn: 'Una función puede terminar sin devolver un valor',
  useStlAlgorithm: 'Se podría usar un algoritmo de la biblioteca estándar',
  syntaxError: 'La herramienta no pudo interpretar esta parte del código',
}

/** Alertas de Ruff (Python) más habituales en un curso inicial. */
Object.assign(REGLAS, {
  F401: 'Se importa algo que no se usa',
  F403: 'Se importan todos los nombres de un módulo con *',
  F405: 'Nombre que puede venir de una importación con *',
  F541: 'Texto f-string sin ninguna variable dentro',
  F811: 'Se vuelve a definir un nombre sin haberlo usado',
  F821: 'Se usa un nombre que no está definido',
  F841: 'Variable a la que se asigna un valor y nunca se usa',
  E711: 'Se compara con None usando == en vez de is',
  E712: 'Se compara con True o False usando ==',
  E713: 'Conviene escribir «not in» en vez de «not x in»',
  E714: 'Conviene escribir «is not» en vez de «not x is»',
  E721: 'Se comparan tipos con == en vez de isinstance',
  E731: 'Se asigna una función lambda a un nombre; conviene usar def',
  E741: 'Nombre de variable ambiguo (l, O o I)',
  E902: 'No se pudo leer el archivo',
})

export const LENGUAJES: Record<string, string> = {
  cpp: 'C++',
  python: 'Python',
  java: 'Java',
  csharp: 'C#',
  pascal: 'Pascal',
}

/** Extensiones que acepta el selector de archivos de cada lenguaje. */
export const EXTENSIONES: Record<string, string> = {
  cpp: '.cpp,.cc,.cxx',
  python: '.py',
  java: '.java',
  csharp: '.cs',
  pascal: '.pas,.pp,.lpr',
}

/** Lo que el estudiante debe tener en cuenta para que su código se evalúe. */
export const AYUDA_LENGUAJE: Record<string, string> = {
  cpp: 'Se compila con C++17.',
  python: 'Se ejecuta con Python 3.13. Lee con input() y escribe con print().',
  java: 'La clase principal debe llamarse Main y estar sin paquete (public class Main). Se usa Java 21.',
  csharp: 'Se compila con .NET 8. Puedes usar instrucciones de nivel superior o una clase con Main. Ya están incluidos los using habituales.',
  pascal: 'Se compila con Free Pascal 3.2 en modo predeterminado.',
}

export const fecha = (iso: string) =>
  new Date(iso).toLocaleString('es-BO', { dateStyle: 'short', timeStyle: 'short' })

/** De una fecha ISO al valor de un campo datetime-local (hora local). */
export const aCampoFecha = (iso: string | null | undefined) => {
  if (!iso) return ''
  const d = new Date(iso)
  const dos = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}T${dos(d.getHours())}:${dos(d.getMinutes())}`
}

/** Del valor de un datetime-local a una fecha ISO; vacío = sin plazo. */
export const desdeCampoFecha = (valor: string) =>
  valor ? new Date(valor).toISOString() : null
