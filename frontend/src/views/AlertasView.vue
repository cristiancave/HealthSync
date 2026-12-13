<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { crearListaPaginada } from '@/composables/paginacion';
import ListaPaginadaEstado from '@/components/ListaPaginadaEstado.vue';
import { api } from '@/api';
const datos = ref({ alertas: [], eventos: [] }),
  error = ref(''),
  aviso = ref(''),
  cargando = ref(true),
  ocupado = ref(false),
  editando = ref(null);
const vacio = () => ({
  tipo: 'heart-rate',
  operador: 'mayor',
  umbral: 120,
  activa: true,
  profesional_id: null,
  autorizar_profesional: false,
});
const form = ref(vacio());
const listaProfesionales = crearListaPaginada();
const {
  items: profesionales,
  loading: cargandoProfesionales,
  hasMore: hayMasProfesionales,
  error: errorProfesionales,
} = listaProfesionales;
const buscarProfesional = ref('');
const profesionalElegido = ref(null);
const esperandoBusqueda = ref(false);
let temporizadorBusqueda;
const opcionesProfesionales = computed(() => {
  const actual = profesionalElegido.value;
  if (
    actual &&
    actual.id === form.value.profesional_id &&
    !profesionales.value.some((p) => p.id === actual.id)
  )
    return [actual, ...profesionales.value];
  return profesionales.value;
});
function recordarProfesional() {
  profesionalElegido.value =
    opcionesProfesionales.value.find((p) => p.id === form.value.profesional_id) || null;
  form.value.autorizar_profesional = false;
}
async function cargarProfesionales() {
  clearTimeout(temporizadorBusqueda);
  esperandoBusqueda.value = false;
  await listaProfesionales.reiniciar(
    `/directorio?q=${encodeURIComponent(buscarProfesional.value.trim())}`,
  );
}
function programarBusqueda() {
  clearTimeout(temporizadorBusqueda);
  esperandoBusqueda.value = true;
  listaProfesionales.invalidar();
  temporizadorBusqueda = setTimeout(cargarProfesionales, 300);
}

const nombres = {
  'heart-rate': 'Frecuencia cardíaca (bpm)',
  'step-count': 'Pasos diarios',
  'oxygen-saturation': 'Oxígeno (%)',
  'sleep-duration': 'Sueño (horas)',
};
async function cargar() {
  datos.value = await api('/alertas');
}
onMounted(async () => {
  try {
    await Promise.all([cargar(), cargarProfesionales()]);
  } catch (e) {
    error.value = e.message;
  } finally {
    cargando.value = false;
  }
});
onUnmounted(() => {
  clearTimeout(temporizadorBusqueda);
  listaProfesionales.destruir();
});
function editar(a) {
  profesionalElegido.value = a.profesional_id
    ? { id: a.profesional_id, nombre: a.profesional_nombre || `Profesional #${a.profesional_id}` }
    : null;
  editando.value = a.id;
  form.value = {
    tipo: a.tipo,
    operador: a.operador,
    umbral: Number(a.umbral),
    activa: !!a.activa,
    profesional_id: a.profesional_id,
    autorizar_profesional: !!a.autorizar_profesional,
  };
}
async function guardar() {
  ocupado.value = true;
  error.value = '';
  aviso.value = '';
  try {
    await api(editando.value ? `/alertas/${editando.value}` : '/alertas', {
      metodo: editando.value ? 'PUT' : 'POST',
      cuerpo: form.value,
    });
    aviso.value =
      'Alerta guardada. Los cambios reinician su evaluación y cancelan los avisos anteriores aún no enviados.';
    editando.value = null;
    form.value = vacio();
    await cargar();
  } catch (e) {
    error.value = e.message;
  } finally {
    ocupado.value = false;
  }
}
function fecha(v) {
  return new Date(v).toLocaleString('es-CO', { timeZone: 'America/Bogota' });
}
</script>
<template>
  <section
    ><header class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Seguimiento ficticio</p><h1>Alertas de salud</h1
        ><p class="hs-muted"
          >El robot revisa las últimas lecturas importadas. Estas alertas de demostración no son un
          servicio de emergencias.</p
        ></div
      ><button
        class="hs-btn hs-btn-secondary"
        @click="cargar().catch((e) => (error = e.message))"
        >Actualizar eventos</button
      ></header
    ><p
      v-if="cargando"
      class="hs-loading"
      role="status"
      >Cargando alertas…</p
    ><p
      v-if="error"
      class="hs-notice hs-notice-error"
      role="alert"
      >{{ error }}</p
    ><p
      v-if="aviso"
      class="hs-notice hs-notice-success"
      role="status"
      >{{ aviso }}</p
    ><div class="hs-grid"
      ><article class="hs-card"
        ><h2>{{ editando ? 'Editar alerta' : 'Nueva alerta' }}</h2
        ><form @submit.prevent="guardar"
          ><label class="hs-field"
            >Métrica<select
              v-model="form.tipo"
              class="hs-input"
              ><option
                v-for="(nombre, tipo) in nombres"
                :key="tipo"
                :value="tipo"
                >{{ nombre }}</option
              ></select
            ></label
          ><label class="hs-field"
            >Condición<select
              v-model="form.operador"
              class="hs-input"
              ><option value="mayor">Mayor que</option
              ><option value="menor">Menor que</option></select
            ></label
          ><label class="hs-field"
            >Umbral<input
              v-model.number="form.umbral"
              type="number"
              step="0.001"
              class="hs-input"
              required /></label
          ><label class="hs-field"
            ><span
              ><input
                v-model="form.activa"
                type="checkbox"
              />
              Alerta activa</span
            ></label
          ><label
            class="hs-field"
            for="buscar-profesional-alerta"
            >Buscar profesional por nombre<input
              id="buscar-profesional-alerta"
              v-model="buscarProfesional"
              maxlength="120"
              class="hs-input"
              @input="programarBusqueda"
            /><span class="hs-help"
              >Busca para encontrar más profesionales. Tu selección actual se conserva al
              buscar.</span
            ></label
          ><label class="hs-field"
            >Profesional vinculado (opcional)<select
              v-model="form.profesional_id"
              class="hs-input"
              @change="recordarProfesional"
              ><option :value="null">Ninguno</option
              ><option
                v-for="p in opcionesProfesionales"
                :key="p.id"
                :value="p.id"
                >{{ p.nombre }}</option
              ></select
            ></label
          ><p
            v-if="
              !cargandoProfesionales &&
              !esperandoBusqueda &&
              !errorProfesionales &&
              !profesionales.length
            "
            class="hs-help"
            >No hay coincidencias para esta búsqueda. La selección actual se conserva.</p
          ><ListaPaginadaEstado
            :cantidad="profesionales.length"
            :has-more="hayMasProfesionales"
            :loading="cargandoProfesionales || esperandoBusqueda"
            :error="errorProfesionales"
            nombre="perfiles"
            @mas="listaProfesionales.cargarMas"
            @reintentar="listaProfesionales.reintentar"
          /><label class="hs-field"
            ><span
              ><input
                v-model="form.autorizar_profesional"
                type="checkbox"
                :disabled="!form.profesional_id"
              />
              Autorizar avisos a este profesional</span
            ><span class="hs-help"
              >Permiso independiente del consentimiento de una consulta. Edita la alerta para
              revocarlo.</span
            ></label
          ><div class="hs-actions"
            ><button
              class="hs-btn"
              :disabled="ocupado"
              >Guardar alerta</button
            ><button
              v-if="editando"
              type="button"
              class="hs-btn hs-btn-secondary"
              @click="
                editando = null;
                form = vacio();
              "
              >Cancelar edición</button
            ></div
          ></form
        ></article
      ><article class="hs-card"
        ><h2>Mis alertas</h2
        ><p
          v-if="!datos.alertas.length"
          class="hs-muted"
          >Aún no tienes alertas.</p
        ><div
          v-for="a in datos.alertas"
          :key="a.id"
          class="hs-section-gap"
          ><span class="hs-badge">{{ a.activa ? 'Activa' : 'Pausada' }}</span
          ><h3>{{ nombres[a.tipo] }}</h3
          ><p
            >{{ a.operador === 'mayor' ? 'Mayor' : 'Menor' }} que {{ a.umbral }}<br />{{
              a.autorizar_profesional
                ? `Avisos autorizados a ${a.profesional_nombre}`
                : 'Solo avisos al paciente'
            }}</p
          ><button
            class="hs-btn hs-btn-secondary"
            @click="editar(a)"
            >Editar o revocar permisos</button
          ></div
        ></article
      ></div
    ><article class="hs-card hs-section-gap"
      ><h2>Historial de episodios</h2
      ><p class="hs-muted"
        >Un aviso por episodio; se rearma al importar una lectura nueva que vuelve a la condición
        normal. Solo se evalúan lecturas de los últimos dos días.</p
      ><p v-if="!datos.eventos.length">Todavía no hay episodios registrados.</p
      ><p
        v-for="e in datos.eventos"
        :key="e.id"
        >Evento #{{ e.id }} · {{ nombres[e.tipo] }}: {{ e.valor }} {{ e.unidad }} ·
        {{ fecha(e.tomada_en) }}</p
      ></article
    ></section
  >
</template>
