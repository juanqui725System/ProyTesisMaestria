<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";
import { RouterLink } from "vue-router";
import ErroresFrecuentes from "../../components/docente/ErroresFrecuentes.vue";
import ExportarDatos from "../../components/docente/ExportarDatos.vue";
import SinCurso from "../../components/docente/SinCurso.vue";
import Indicador from "../../components/docente/Indicador.vue";
import { obtenerPanel } from "../../services/panel";
import { listarPracticas } from "../../services/practicas";
import { listarGrupos } from "../../services/usuarios";
import { cursos } from "../../store/curso";
import type { FiltrosPanel, Grupo, Panel, ResumenPractica } from "../../types";
import { ESTADOS, REGLAS, VEREDICTOS, fecha } from "../../utils/textos";

const filtros = reactive<FiltrosPanel>({
  practica_id: undefined,
  grupo_id: undefined,
  desde: "",
  hasta: "",
});
const practicas = ref<ResumenPractica[]>([]);
const grupos = ref<Grupo[]>([]);
const panel = ref<Panel | null>(null);
const error = ref("");
const cargando = ref(true);
let consulta = 0; // descarta respuestas de filtros anteriores

const nombresVeredicto = { ...VEREDICTOS, no_compila: ESTADOS.no_compila };

const porcentaje = (valor: number | null) =>
  valor === null ? null : `${valor.toLocaleString("es-BO")} %`;

function duracion(horas: number | null) {
  if (horas === null) return null;
  if (horas < 1) return `${Math.round(horas * 60)} min`;
  return `${horas.toLocaleString("es-BO")} h`;
}

const detalleHoras = computed(
  () =>
    `Mediana. Promedio: ${duracion(panel.value?.horas_promedio ?? null)}, ` +
    `${panel.value?.publicadas} publicadas`
);

const detalleConcordancia = computed(() => {
  const c = panel.value?.concordancia;
  if (!c?.pares) {
    return "Diferencia entre la nota del sistema y la tuya. Aún no calificas entregas.";
  }
  const r = c.correlacion == null ? "" : ` · correlación ${c.correlacion}`;
  return (
    `Diferencia media en ${c.pares} entregas calificadas · ` +
    `${porcentaje(c.porcentaje_dentro_de_10 ?? null)} a 10 puntos o menos${r}`
  );
});

async function cargar() {
  const turno = ++consulta;
  cargando.value = true;
  error.value = "";
  if (cursos.actual === null) {
    cargando.value = false;
    return;
  }
  try {
    const datos = await obtenerPanel({ ...filtros, curso_id: cursos.actual });
    if (turno === consulta) panel.value = datos;
  } catch (e) {
    if (turno !== consulta) return;
    error.value = (e as Error).message;
    panel.value = null; // no dejar cifras que no corresponden a los filtros
  } finally {
    if (turno === consulta) cargando.value = false;
  }
}

watch(filtros, cargar);

onMounted(async () => {
  cargar();
  if (cursos.actual === null) return;
  try {
    [practicas.value, grupos.value] = await Promise.all([
      listarPracticas(cursos.actual),
      listarGrupos(cursos.actual),
    ]);
  } catch (e) {
    error.value = (e as Error).message;
  }
});
</script>

<template>
  <div>
    <SinCurso />
    <div class="titulo">
      <h1>Panel</h1>
      <button class="secundario" :disabled="cargando" @click="cargar">
        Actualizar
      </button>
    </div>

    <div class="tarjeta fila">
      <label>
        Grupo
        <select v-model="filtros.grupo_id">
          <option :value="undefined">Todos</option>
          <option v-for="g in grupos" :key="g.id" :value="g.id">
            {{ g.nombre }} ({{ g.tipo }})
          </option>
        </select>
      </label>
      <label>
        Práctica
        <select v-model="filtros.practica_id">
          <option :value="undefined">Todas</option>
          <option v-for="p in practicas" :key="p.id" :value="p.id">
            {{ p.titulo }}
          </option>
        </select>
      </label>
      <label>
        Enviadas desde
        <input v-model="filtros.desde" type="date" />
      </label>
      <label>
        Hasta
        <input v-model="filtros.hasta" type="date" />
      </label>
    </div>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="cargando && !panel">Cargando…</p>

    <div v-if="panel" :class="{ cargando }">
      <dl class="indicadores">
        <Indicador
          titulo="Por revisar"
          :valor="panel.por_revisar"
          :detalle="`${panel.retro_en_cola} en cola, ${panel.retro_fallidas} con fallo`"
        />
        <Indicador
          titulo="Entregas"
          :valor="panel.entregas"
          :detalle="`${panel.entregas_hoy} hoy, ${panel.estudiantes} estudiantes`"
        />
        <Indicador
          titulo="Evaluaciones sin fallos del sistema"
          :valor="porcentaje(panel.porcentaje_sin_fallos)"
          :detalle="`${panel.fallos_sistema} fallos en ${panel.ejecuciones} ejecuciones`"
        />
        <Indicador
          titulo="Casos superados por entrega"
          :valor="porcentaje(panel.porcentaje_casos)"
          detalle="Promedio; las que no compilan cuentan como 0"
        />
        <Indicador
          titulo="Alertas por entrega"
          :valor="panel.alertas_promedio"
          :detalle="`Promedio de ${panel.analizadas} entregas analizadas`"
        />
        <Indicador
          titulo="Observaciones de la IA correctas"
          :valor="porcentaje(panel.porcentaje_correctas)"
          :detalle="`De ${panel.observaciones_valoradas} valoradas y publicadas`"
        />
        <Indicador
          titulo="Concordancia con tu nota"
          :valor="panel.concordancia.pares ? `${panel.concordancia.diferencia_media} pts` : null"
          :detalle="detalleConcordancia"
        />
        <Indicador
          titulo="Tiempo hasta la retroalimentación"
          :valor="duracion(panel.horas_mediana)"
          :detalle="detalleHoras"
        />
      </dl>

      <section class="tarjeta">
        <h2>Pendientes de revisión más antiguas</h2>
        <p v-if="!panel.pendientes.length" class="nota">
          No hay borradores por revisar con estos filtros.
        </p>
        <div v-else class="tabla">
          <table>
            <thead>
              <tr>
                <th>Estudiante</th>
                <th>Práctica</th>
                <th>Intento</th>
                <th>Enviada</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in panel.pendientes" :key="p.entrega">
                <td>
                  {{ p.estudiante }}
                  <span v-if="p.nombre" class="nota">{{ p.nombre }}</span>
                </td>
                <td>{{ p.practica }}</td>
                <td>{{ p.intento }}</td>
                <td>{{ fecha(p.enviada) }}</td>
                <td>
                  <RouterLink :to="`/docente/entregas/${p.entrega}`">
                    Revisar
                  </RouterLink>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <RouterLink
          v-if="panel.por_revisar > panel.pendientes.length"
          to="/docente/entregas?retroalimentacion=borrador"
        >
          Ver todas las entregas por revisar
        </RouterLink>
      </section>

      <section class="tarjeta">
        <h2>Estudiantes que resolvieron cada práctica</h2>
        <p class="nota">
          Porcentaje, entre quienes la intentaron, que superó todos los casos en
          algún intento.
        </p>
        <p v-if="!panel.practicas.length" class="nota">Sin entregas.</p>
        <ul v-else class="barras">
          <li v-for="p in panel.practicas" :key="p.id">
            <span>{{ p.titulo }}</span>
            <span class="pista" aria-hidden="true">
              <span class="barra" :style="{ width: `${p.porcentaje}%` }" />
            </span>
            <strong>{{ porcentaje(p.porcentaje) }}</strong>
            <span class="nota">
              {{ p.resolvieron }} de {{ p.estudiantes }} estudiantes ·
              Intentos por estudiante: {{ p.intentos_promedio }}
            </span>
          </li>
        </ul>
      </section>

      <div class="columnas">
        <ErroresFrecuentes
          titulo="Resultados con error más frecuentes"
          :errores="panel.errores.veredictos"
          :nombres="nombresVeredicto"
        />
        <ErroresFrecuentes
          titulo="Alertas del código más frecuentes"
          :errores="panel.errores.reglas"
          :nombres="REGLAS"
        />
      </div>

      <p class="nota">
        Solo se cuentan entregas de estudiantes. El filtro de grupo usa el grupo
        actual de cada estudiante.
      </p>
    </div>

    <ExportarDatos v-if="cursos.actual !== null" :curso-id="cursos.actual" />
  </div>
</template>
