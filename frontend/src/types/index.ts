/** Formas de los datos que entrega la API. */

export type Rol = 'estudiante' | 'docente'

export interface Sesion {
  ficha: string
  /** Código anónimo. Con el correo, el estudiante ingresa; el código es el de la investigación. */
  codigo: string
  correo?: string | null
  /** Nombre y apellidos, para quien tiene datos personales. */
  nombre?: string | null
  /** Nombre que el estudiante eligió para verse. */
  apodo?: string | null
  administrador?: boolean
  rol: Rol
}

export interface Consentimiento {
  version: string
  texto: string
}

export interface DatosRegistro {
  correo: string
  nombres: string
  apellidos: string
  apodo: string
  clave: string
  codigo_inscripcion: string
  consentimiento: boolean
  version_consentimiento: string
}

export interface Inscripcion {
  id: number
  codigo: string
  grupo_id: number
  grupo: string
  activo: boolean
  /** Último día válido (AAAA-MM-DD), o nulo si no vence. */
  vence: string | null
  vigente: boolean
  registrados: number
}

export interface ResumenPractica {
  id: number
  curso_id?: number
  curso?: string
  titulo: string
  /** Práctica a la que pertenece el ejercicio; vacío = suelta. */
  grupo?: string
  /** Solo en la lista del estudiante: superó todos los casos alguna vez. */
  resuelta?: boolean
  lenguaje: string
  publicada: boolean
  /** Hasta cuándo se reciben entregas; null = sin plazo. */
  fecha_limite?: string | null
  cerrada?: boolean
}

export interface Caso {
  nombre: string
  oculto: boolean
  /** El estudiante no recibe entrada ni salida de los casos ocultos. */
  entrada?: string
  salida?: string
}

export interface Practica extends ResumenPractica {
  enunciado: string
  formato_entrada: string
  formato_salida: string
  limite_segundos: number
  limite_memoria_mb: number
  casos: Caso[]
  /** Solo para el docente. */
  tiene_entregas?: boolean
}

/** Lo que se envía al crear o editar una práctica. */
export interface DatosPractica {
  curso_id: number
  titulo: string
  grupo: string
  enunciado: string
  formato_entrada: string
  formato_salida: string
  lenguaje: string
  limite_segundos: number
  limite_memoria_mb: number
  publicada: boolean
  fecha_limite: string | null
  casos: Required<Caso>[]
}

export type EstadoEntrega =
  | 'pendiente'
  | 'en_proceso'
  | 'evaluada'
  | 'no_compila'
  | 'error_sistema'

export interface ResumenEntrega {
  id: number
  practica_id: number
  usuario_id: number
  intento: number
  estado: EstadoEntrega
  enviada: string
  /** Los siguientes campos solo llegan al docente. */
  estudiante?: string
  practica?: string
  casos_superados?: number | null
  casos_totales?: number | null
  alertas?: number | null
  retroalimentacion?: EstadoRetro | null
  /** Solo si el curso permite mostrar nombres. */
  nombre?: string | null
}

export type EstadoRetro =
  | 'pendiente'
  | 'generando'
  | 'borrador'
  | 'fallo'
  | 'publicada'

export type TipoObservacion =
  | 'compilacion'
  | 'error_logico'
  | 'ejecucion'
  | 'calidad'
  | 'buena_practica'

export type Valoracion = 'correcta' | 'incorrecta'

export interface Observacion {
  tipo: TipoObservacion
  linea: number
  explicacion: string
  sugerencia: string
  /** Los siguientes campos solo llegan al docente. */
  id?: number | null
  origen?: 'ia' | 'docente'
  valoracion?: Valoracion | null
}

export interface Retroalimentacion {
  /** El estudiante solo recibe 'en_revision' hasta que se publica. */
  estado: EstadoRetro | 'en_revision'
  resumen?: string
  fortalezas?: string
  publicada?: string | null
  observaciones?: Observacion[]
  /** Solo para el docente. */
  id?: number
  modelo?: string
  fallo?: string
  tokens_entrada?: number | null
  tokens_salida?: number | null
}

/** Lo que envía el docente al guardar o publicar. */
export interface Revision {
  resumen: string
  fortalezas: string
  observaciones: Omit<Observacion, 'origen'>[]
  publicar: boolean
}

export interface Hallazgo {
  linea: number
  columna: number
  severidad: string
  regla: string
  mensaje: string
}

/** Las medidas llegan vacías cuando el análisis falló. */
export interface Analisis {
  estado: 'completo' | 'fallo'
  herramientas: string
  total_alertas: number | null
  lineas_codigo: number | null
  total_funciones: number | null
  complejidad_maxima: number | null
  complejidad_promedio: number | null
  duplicacion: number | null
  funciones: {
    nombre: string
    linea: number
    complejidad: number
    lineas: number
    parametros: number
  }[]
  hallazgos: Hallazgo[]
  /** Solo para el docente. */
  fallo?: string
}

export interface ResultadoCaso {
  nombre: string
  veredicto: string
  oculto: boolean
  segundos: number
  entrada?: string
  salida_esperada?: string
  salida_obtenida?: string
  errores?: string
}

export interface Entrega extends ResumenEntrega {
  codigo: string
  evaluacion: {
    mensajes_compilacion: string
    casos_superados: number
    casos_totales: number
    segundos: number
    casos: ResultadoCaso[]
    analisis: Analisis | null
    retroalimentacion: Retroalimentacion | null
    fallo_sistema?: string
  } | null
  /** Solo para el docente. */
  nota?: NotaEntrega
}

export interface CriterioNota {
  puntos: number
  maximo: number
  medido: boolean
}

export interface NotaSistema {
  total: number
  /** Falso si faltó el análisis estático: la nota se llevó a 100 sin ese criterio. */
  completa: boolean
  criterios: Record<string, CriterioNota>
}

export interface NotaEntrega {
  docente: number | null
  se_puede_calificar: boolean
  /** Nulo hasta que el docente pone su nota. */
  sistema: NotaSistema | null
  version: string
  descripcion: Record<string, string>
}

export interface FiltrosEntregas {
  curso_id?: number
  practica_id?: number
  usuario_id?: number
  grupo_id?: number
  estado?: EstadoEntrega
  retroalimentacion?: EstadoRetro
  limite?: number
  desde?: number
}

export interface ErrorFrecuente {
  clave: string
  entregas: number
  estudiantes: number
}

export interface FiltrosPanel {
  curso_id?: number
  practica_id?: number
  grupo_id?: number
  desde?: string
  hasta?: string
}

/** Un valor nulo significa que todavía no hay datos para calcularlo. */
export interface Concordancia {
  pares: number
  diferencia_media?: number
  sesgo?: number
  porcentaje_dentro_de_10?: number | null
  correlacion?: number | null
}

export interface Panel {
  concordancia: Concordancia
  entregas: number
  entregas_hoy: number
  estudiantes: number
  ejecuciones: number
  fallos_sistema: number
  porcentaje_sin_fallos: number | null
  porcentaje_casos: number | null
  alertas_promedio: number | null
  analizadas: number
  por_revisar: number
  retro_fallidas: number
  retro_en_cola: number
  publicadas: number
  horas_promedio: number | null
  horas_mediana: number | null
  observaciones_valoradas: number
  porcentaje_correctas: number | null
  practicas: {
    id: number
    titulo: string
    estudiantes: number
    resolvieron: number
    porcentaje: number
    intentos_promedio: number
  }[]
  errores: { veredictos: ErrorFrecuente[]; reglas: ErrorFrecuente[] }
  pendientes: {
    entrega: number
    estudiante: string
    nombre?: string | null
    practica: string
    intento: number
    enviada: string
  }[]
}

export interface ReferenciaEntrega {
  entrega: number
  practica_id: number
  practica: string
  intento: number
}

export interface MiPanel {
  publicadas: number
  resueltas: number
  entregas: number
  practicas: {
    id: number
    titulo: string
    curso: string
    estado: 'sin_enviar' | 'en_curso' | 'resuelta'
    intentos: number
    /** Máximo de casos superados; nulo si ningún intento compiló. */
    mejor: number | null
    casos: number
  }[]
  retroalimentaciones: (ReferenciaEntrega & {
    resumen: string
    publicada: string
  })[]
  recientes: (ReferenciaEntrega & {
    estado: EstadoEntrega
    enviada: string
    superados: number | null
    totales: number | null
  })[]
  errores: {
    veredictos: { clave: string; entregas: number }[]
    reglas: { clave: string; entregas: number }[]
  }
}

export type TipoGrupo = 'experimental' | 'control'

export interface Grupo {
  id: number
  curso_id?: number
  nombre: string
  tipo: TipoGrupo
  /** Solo en el listado del docente. */
  estudiantes?: number
  codigos?: number
  /** Si hay entregas, el tipo ya no puede cambiar. */
  con_entregas?: boolean
}

/** Un estudiante inscrito en un curso, con su paralelo en él. */
export interface Estudiante {
  id: number
  codigo: string
  /** Nulos en las cuentas que creó el docente. */
  correo: string | null
  nombres: string
  apellidos: string
  apodo: string
  grupo_id: number
  /** Falso si el docente lo retiró del paralelo. */
  matricula_activa: boolean
}

export interface DocenteCurso {
  id: number
  codigo: string
  correo: string | null
  nombre: string
  /** Paralelos que dicta; null si dicta todos los del curso. */
  grupos?: number[] | null
}

export interface Curso {
  id: number
  nombre: string
  gestion: string
  activo: boolean
  mostrar_nombres: boolean
  docentes: DocenteCurso[]
  paralelos: number
  lista_paralelos: { id: number; nombre: string }[]
  estudiantes: number
  practicas: number
}

/** Una cuenta de docente, para el administrador. */
export interface CuentaDocente extends DocenteCurso {
  activo: boolean
  administrador: boolean
  cursos: number
}
