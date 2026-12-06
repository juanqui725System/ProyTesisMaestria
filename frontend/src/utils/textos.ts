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

export const LENGUAJES: Record<string, string> = { cpp: 'C++' }

export const fecha = (iso: string) =>
  new Date(iso).toLocaleString('es-BO', { dateStyle: 'short', timeStyle: 'short' })
