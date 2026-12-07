<script setup lang="ts">
import { confirmar } from '../../utils/dialogos'
import { computed, onMounted, ref } from 'vue'
import { RouterLink, onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import FormularioCaso from '../../components/docente/FormularioCaso.vue'
import { cambiarPractica, crearPractica, listarPracticas, obtenerPractica } from '../../services/practicas'
import SinCurso from '../../components/docente/SinCurso.vue'
import { cursos } from '../../store/curso'
import type { DatosPractica } from '../../types'
import { AYUDA_LENGUAJE, LENGUAJES, aCampoFecha, desdeCampoFecha } from '../../utils/textos'

const ruta = useRoute()
const router = useRouter()
const id = ruta.params.id ? Number(ruta.params.id) : null
const original = Number(ruta.query.copiar) || null

// La clave local mantiene cada formulario unido a su caso al quitar otros.
let siguiente = 0
const casoVacio = () => ({ nombre: '', entrada: '', salida: '', oculto: false })
const claves = ref<number[]>([siguiente++])

const datos = ref<DatosPractica>({
  curso_id: cursos.actual ?? 0,
  titulo: '',
  grupo: '',
  enunciado: '',
  formato_entrada: '',
  formato_salida: '',
  lenguaje: 'cpp',
  limite_segundos: 2,
  limite_memoria_mb: 256,
  publicada: false,
  fecha_limite: null,
  casos: [casoVacio()],
})
const bloqueado = ref(false)
const listo = ref(!id && !original)
const error = ref('')
const guardando = ref(false)

const instantanea = ref('')
const sinGuardar = computed(
  () => listo.value && JSON.stringify(datos.value) !== instantanea.value,
)
instantanea.value = JSON.stringify(datos.value)

const gruposExistentes = ref<string[]>([])

onMounted(async () => {
  if (cursos.actual !== null) {
    listarPracticas(cursos.actual)
      .then((l) => {
        gruposExistentes.value = [...new Set(l.map((p) => p.grupo ?? ''))].filter(Boolean)
      })
      .catch(() => {})
  }
  const origen = id ?? original
  if (!origen) return
  try {
    const practica = await obtenerPractica(origen)
    datos.value = {
      // Una práctica editada conserva su curso; una copia va al curso actual.
      curso_id: id ? practica.curso_id! : (cursos.actual ?? practica.curso_id!),
      titulo: id ? practica.titulo : `${practica.titulo} (copia)`.slice(0, 200),
      grupo: practica.grupo ?? '',
      enunciado: practica.enunciado,
      formato_entrada: practica.formato_entrada,
      formato_salida: practica.formato_salida,
      lenguaje: practica.lenguaje,
      limite_segundos: practica.limite_segundos,
      limite_memoria_mb: practica.limite_memoria_mb,
      publicada: id ? practica.publicada : false,
      fecha_limite: id ? (practica.fecha_limite ?? null) : null,
      casos: practica.casos.map((c) => ({
        nombre: c.nombre,
        entrada: c.entrada ?? '',
        salida: c.salida ?? '',
        oculto: c.oculto,
      })),
    }
    claves.value = datos.value.casos.map(() => siguiente++)
    bloqueado.value = Boolean(id && practica.tiene_entregas)
    instantanea.value = JSON.stringify(datos.value)
    listo.value = true
  } catch (e) {
    error.value = (e as Error).message
  }
})

function agregar() {
  datos.value.casos.push(casoVacio())
  claves.value.push(siguiente++)
}

function quitar(i: number) {
  datos.value.casos.splice(i, 1)
  claves.value.splice(i, 1)
}

async function guardar() {
  error.value = ''
  if (!datos.value.curso_id) {
    error.value = 'Elige o crea un curso antes de guardar.'
    return
  }
  guardando.value = true
  try {
    if (id) await cambiarPractica(id, datos.value)
    else await crearPractica(datos.value)
    instantanea.value = JSON.stringify(datos.value)
    router.push('/docente/practicas')
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    guardando.value = false
  }
}

onBeforeRouteLeave(async (destino) => {
  if (destino.name === 'ingreso' || !sinGuardar.value) return true
  return confirmar('Hay cambios sin guardar. ¿Salir de todos modos?', 'Salir')
})
</script>

<template>
  <div>
    <SinCurso v-if="!id" />
    <h1>{{ id ? 'Editar práctica' : 'Nueva práctica' }}</h1>
    <p v-if="!listo && !error">Cargando…</p>
    <p v-if="error && !listo" class="error" role="alert">{{ error }}</p>
  
    <form v-if="listo" @submit.prevent="guardar">
      <p v-if="bloqueado" class="aviso">
        Esta práctica ya tiene entregas. Para no alterar los resultados registrados, no se
        pueden cambiar los casos ni los límites. Usa "Duplicar" para crear otra versión.
      </p>
  
      <section class="tarjeta">
        <label>
          Título
          <input v-model="datos.titulo" required maxlength="200" />
        </label>
        <label>
          Práctica a la que pertenece (opcional)
          <input v-model="datos.grupo" maxlength="120" list="grupos-existentes"
                 placeholder="Ej. Práctica 1" />
          <datalist id="grupos-existentes">
            <option v-for="g in gruposExistentes" :key="g" :value="g" />
          </datalist>
          <span class="nota">
            Si esta práctica tiene varios ejercicios, crea uno por ejercicio y
            escribe aquí el mismo nombre en todos: el estudiante los verá juntos.
          </span>
        </label>
        <label>
          Enunciado
          <textarea v-model="datos.enunciado" required rows="6" maxlength="20000" />
        </label>
        <div class="pareja">
          <label>
            Descripción de la entrada
            <textarea v-model="datos.formato_entrada" rows="4" maxlength="4000"
                      placeholder="Qué datos se leen, en qué orden y entre qué valores. Ej.: La primera línea contiene N (0 a 1000). La segunda, N enteros." />
          </label>
          <label>
            Descripción de la salida
            <textarea v-model="datos.formato_salida" rows="4" maxlength="4000"
                      placeholder="Qué se debe mostrar y con qué formato. Ej.: Un solo número entero: la suma, sin mensajes adicionales." />
          </label>
        </div>
        <div class="fila">
          <label>
            Lenguaje
            <select v-model="datos.lenguaje" :disabled="bloqueado">
              <option v-for="(nombre, clave) in LENGUAJES" :key="clave" :value="clave">
                {{ nombre }}
              </option>
            </select>
            <span class="nota">{{ AYUDA_LENGUAJE[datos.lenguaje] }}</span>
          </label>
          <label>
            Tiempo por caso (s)
            <input v-model.number="datos.limite_segundos" type="number" min="1" max="10"
                   required :disabled="bloqueado" />
          </label>
          <label>
            Memoria (MB)
            <input v-model.number="datos.limite_memoria_mb" type="number" min="32" max="512"
                   required :disabled="bloqueado" />
          </label>
        </div>
        <label>
          Fecha límite de entrega (opcional)
          <input
            type="datetime-local"
            :value="aCampoFecha(datos.fecha_limite)"
            @input="datos.fecha_limite = desdeCampoFecha(($event.target as HTMLInputElement).value)"
          />
          <span class="nota">
            Después de esta fecha y hora el estudiante ya no puede enviar. Vacío:
            sin plazo. Puedes cambiarla aunque ya haya entregas.
            Si la práctica tiene varios ejercicios, al cambiarla se aplica a
            todos los del mismo grupo.
          </span>
        </label>
        <label class="casilla">
          <input v-model="datos.publicada" type="checkbox" />
          Publicada (visible para los estudiantes)
        </label>
      </section>
  
      <section class="tarjeta">
        <h2>Casos de prueba</h2>
        <FormularioCaso
          v-for="(_, i) in datos.casos" :key="claves[i]" v-model="datos.casos[i]"
          :numero="i + 1" :bloqueado="bloqueado" :unico="datos.casos.length === 1"
          @quitar="quitar(i)"
        />
        <button type="button" class="secundario"
                :disabled="bloqueado || datos.casos.length >= 50" @click="agregar">
          Agregar caso
        </button>
      </section>
  
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="acciones">
        <button :disabled="guardando">{{ guardando ? 'Guardando…' : 'Guardar' }}</button>
        <RouterLink to="/docente/practicas">Cancelar</RouterLink>
      </div>
    </form>
  </div>


</template>
