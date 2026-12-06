import { createRouter, createWebHistory } from 'vue-router'
import { estado } from '../store/sesion'
import type { Rol } from '../types'
import DetalleEntrega from '../views/docente/DetalleEntrega.vue'
import EditarPractica from '../views/docente/EditarPractica.vue'
import GestionCursos from '../views/docente/GestionCursos.vue'
import GestionDocentes from '../views/docente/GestionDocentes.vue'
import GestionEstudiantes from '../views/docente/GestionEstudiantes.vue'
import GestionPracticas from '../views/docente/GestionPracticas.vue'
import PanelDocente from '../views/docente/PanelDocente.vue'
import RevisionEntregas from '../views/docente/RevisionEntregas.vue'
import ListaPracticas from '../views/estudiante/ListaPracticas.vue'
import PanelEstudiante from '../views/estudiante/PanelEstudiante.vue'
import VistaPractica from '../views/estudiante/VistaPractica.vue'
import Ingreso from '../views/Ingreso.vue'
import Registro from '../views/Registro.vue'

declare module 'vue-router' {
  interface RouteMeta {
    rol?: Rol
    /** Solo para administradores. */
    admin?: boolean
  }
}

const estudiante = { rol: 'estudiante' as const }
const docente = { rol: 'docente' as const }

export const inicio = () =>
  estado.sesion?.rol === 'docente' ? '/docente/panel' : '/'

export const rutas = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/ingreso', name: 'ingreso', component: Ingreso },
    { path: '/registro', name: 'registro', component: Registro },

    { path: '/', component: PanelEstudiante, meta: estudiante },
    { path: '/practicas', component: ListaPracticas, meta: estudiante },
    { path: '/practicas/:id(\\d+)', component: VistaPractica, meta: estudiante },

    { path: '/docente/panel', component: PanelDocente, meta: docente },
    { path: '/docente/cursos', component: GestionCursos, meta: docente },
    {
      path: '/docente/docentes',
      component: GestionDocentes,
      meta: { ...docente, admin: true },
    },
    { path: '/docente/practicas', component: GestionPracticas, meta: docente },
    { path: '/docente/practicas/nueva', component: EditarPractica, meta: docente },
    { path: '/docente/practicas/:id(\\d+)', component: EditarPractica, meta: docente },
    { path: '/docente/estudiantes', component: GestionEstudiantes, meta: docente },
    { path: '/docente/entregas', component: RevisionEntregas, meta: docente },
    { path: '/docente/entregas/:id(\\d+)', component: DetalleEntrega, meta: docente },

    { path: '/:resto(.*)*', redirect: '/' },
  ],
})

// La seguridad real está en la API; esto solo dirige la navegación.
rutas.beforeEach((destino) => {
  const publica = destino.name === 'ingreso' || destino.name === 'registro'
  if (!estado.sesion) {
    return publica ? true : { name: 'ingreso' }
  }
  if (
    publica ||
    destino.meta.rol !== estado.sesion.rol ||
    (destino.meta.admin && !estado.sesion.administrador)
  ) {
    return inicio()
  }
})
