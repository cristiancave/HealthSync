<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { api } from '@/api';
import { crearListaPaginada } from '@/composables/paginacion';
import ListaPaginadaEstado from '@/components/ListaPaginadaEstado.vue';
import { sesion } from '@/sesion';
const profesional = computed(() => sesion.usuario?.rol === 'profesional');
const listaConsultas = crearListaPaginada();
const listaFranjas = crearListaPaginada();
const {
  items: citas,
  hasMore: hayMasConsultas,
  loading: cargandoConsultas,
  error: errorConsultas,
} = listaConsultas;
const {
  items: franjas,
  hasMore: hayMasFranjas,
  loading: cargandoFranjas,
  error: errorFranjas,
} = listaFranjas;
const detalle = ref(null),
  metricas = ref([]),
  error = ref(''),
  aviso = ref(''),
  cargando = ref(true),
  ocupado = ref(false);
const inicio = ref(''),
  texto = ref(''),
  diagnostico = ref(''),
  notas = ref(''),
  configuracion = ref({});
const clavesReserva = new Map();
let claveMensaje = null,
  temporizador = null;
let montado = true,
  seleccionId = null,
  generacion = 0,
  peticionDetalle = 0,
  peticionMetricas = 0;
function fecha(v) {
  return v ? new Date(v).toLocaleString('es-CO', { timeZone: 'America/Bogota' }) : '';
}
function inicioUTC(v) {
  return new Date(`${v}-05:00`).toISOString();
}
function vigente(id, version) {
  return montado && seleccionId === id && generacion === version;
}
function invalidarMetricas() {
  peticionMetricas++;
  metricas.value = [];
}
function cerrarVista() {
  generacion++;
  peticionDetalle++;
  seleccionId = null;
  detalle.value = null;
  invalidarMetricas();
}
async function cargarFranjas() {
  const ruta = profesional.value
    ? `/disponibilidades?profesional_id=${sesion.usuario.id}`
    : '/disponibilidades';
  const pagina = await listaFranjas.reiniciar(ruta);
  if (montado && pagina) configuracion.value = pagina;
}
async function reintentarFranjas() {
  const pagina = await listaFranjas.reintentar();
  if (montado && pagina) configuracion.value = pagina;
}
async function cargar() {
  await Promise.all([listaConsultas.reiniciar('/consultas'), cargarFranjas()]);
}
async function refrescarDetalle() {
  const id = seleccionId,
    version = generacion;
  if (!detalle.value || id === null) return;
  const peticion = ++peticionDetalle;
  try {
    const respuesta = await api(`/consultas/${id}`);
    if (!vigente(id, version) || peticion !== peticionDetalle) return;
    detalle.value = respuesta.consulta;
    if (!detalle.value.consentimiento || detalle.value.estado !== 'en_curso') invalidarMetricas();
  } catch (e) {
    if (vigente(id, version) && peticion === peticionDetalle) {
      error.value = e.message;
      invalidarMetricas();
    }
  }
}
async function abrir(id) {
  const version = ++generacion;
  seleccionId = id;
  const peticion = ++peticionDetalle;
  detalle.value = null;
  invalidarMetricas();
  error.value = '';
  try {
    const respuesta = await api(`/consultas/${id}`);
    if (!vigente(id, version) || peticion !== peticionDetalle) return;
    detalle.value = respuesta.consulta;
    diagnostico.value = detalle.value.diagnostico || '';
    notas.value = detalle.value.notas || '';
    texto.value = '';
    claveMensaje = null;
  } catch (e) {
    if (vigente(id, version) && peticion === peticionDetalle) error.value = e.message;
  }
}
async function ejecutar(fn) {
  if (ocupado.value) return;
  ocupado.value = true;
  error.value = '';
  aviso.value = '';
  try {
    await fn();
    if (!montado) return;
    await cargar();
    await refrescarDetalle();
  } catch (e) {
    if (montado) error.value = e.message;
  } finally {
    if (montado) ocupado.value = false;
  }
}
async function publicar() {
  await ejecutar(async () => {
    await api('/disponibilidades', { metodo: 'POST', cuerpo: { inicio: inicioUTC(inicio.value) } });
    if (montado) {
      aviso.value = 'Disponibilidad publicada.';
      inicio.value = '';
    }
  });
}
async function reservar(id) {
  const version = generacion;
  await ejecutar(async () => {
    if (!clavesReserva.has(id)) clavesReserva.set(id, crypto.randomUUID());
    const r = await api('/consultas', {
      metodo: 'POST',
      cuerpo: { disponibilidad_id: id, clave_idempotencia: clavesReserva.get(id) },
    });
    clavesReserva.delete(id);
    if (!montado) return;
    aviso.value = `Consulta #${r.id} confirmada. Se descontaron ${r.costo} créditos.`;
    if (generacion === version) await abrir(r.id);
  });
}
async function actuar(accion, cuerpo = {}) {
  if (!detalle.value) return;
  const id = seleccionId;
  peticionDetalle++;
  invalidarMetricas();
  await ejecutar(async () => {
    await api(`/consultas/${id}/${accion}`, { metodo: 'POST', cuerpo });
    if (montado) aviso.value = 'Cambio confirmado.';
  });
}
async function enviar() {
  if (!detalle.value) return;
  const id = seleccionId,
    version = generacion,
    mensaje = texto.value;
  await ejecutar(async () => {
    claveMensaje ||= crypto.randomUUID();
    await api(`/consultas/${id}/mensajes`, {
      metodo: 'POST',
      cuerpo: { texto: mensaje, clave_idempotencia: claveMensaje },
    });
    if (vigente(id, version) && texto.value === mensaje) {
      texto.value = '';
      claveMensaje = null;
    }
  });
}
async function verMetricas() {
  if (!detalle.value || !detalle.value.consentimiento || detalle.value.estado !== 'en_curso')
    return;
  const id = seleccionId,
    version = generacion,
    peticion = ++peticionMetricas;
  try {
    const respuesta = await api(`/consultas/${id}/metricas`);
    if (
      vigente(id, version) &&
      peticion === peticionMetricas &&
      detalle.value?.consentimiento &&
      detalle.value.estado === 'en_curso'
    )
      metricas.value = respuesta.metricas;
  } catch (e) {
    if (vigente(id, version) && peticion === peticionMetricas) {
      invalidarMetricas();
      error.value = e.message;
    }
  }
}
onMounted(async () => {
  try {
    await cargar();
    if (montado)
      temporizador = setInterval(() => {
        if (detalle.value && !ocupado.value) refrescarDetalle();
      }, 5000);
  } catch (e) {
    if (montado) error.value = e.message;
  } finally {
    if (montado) cargando.value = false;
  }
});
onUnmounted(() => {
  montado = false;
  cerrarVista();
  listaConsultas.destruir();
  listaFranjas.destruir();
  clearInterval(temporizador);
});
</script>
<template>
  <section
    ><header class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Atención escrita</p><h1>Consultas</h1
        ><p class="hs-muted"
          >Agenda, conversa y consulta el historial. Horarios mostrados en Bogotá. Utiliza
          únicamente información ficticia.</p
        ></div
      ></header
    ><p
      v-if="cargando"
      class="hs-loading"
      role="status"
      >Cargando consultas…</p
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
        ><h2>{{ profesional ? 'Publicar disponibilidad' : 'Franjas disponibles' }}</h2
        ><form
          v-if="profesional"
          @submit.prevent="publicar"
          ><p
            >Duración: {{ configuracion.duracion_minutos }} minutos ·
            {{ configuracion.costo }} créditos.</p
          ><label class="hs-field"
            >Inicio (hora de Bogotá)<input
              v-model="inicio"
              class="hs-input"
              type="datetime-local"
              required /></label
          ><button
            class="hs-btn"
            :disabled="ocupado"
            >Publicar franja</button
          ></form
        ><p
          v-if="!franjas.length && !cargandoFranjas && !errorFranjas"
          class="hs-muted"
          >No hay franjas futuras disponibles.</p
        ><div
          v-for="franja in franjas"
          :key="franja.id"
          class="hs-section-gap"
          ><strong>{{ franja.profesional_nombre }}</strong
          ><p
            >{{ fecha(franja.inicio) }} – {{ fecha(franja.fin) }}<br />{{
              franja.costo
            }}
            créditos</p
          ><button
            v-if="!profesional"
            class="hs-btn hs-btn-secondary"
            :disabled="ocupado"
            @click="reservar(franja.id)"
            >Confirmar y pagar</button
          ></div
        ><ListaPaginadaEstado
          :cantidad="franjas.length"
          :has-more="hayMasFranjas"
          :loading="cargandoFranjas"
          :error="errorFranjas"
          nombre="franjas"
          @mas="listaFranjas.cargarMas"
          @reintentar="reintentarFranjas" /></article
      ><article class="hs-card"
        ><h2>Mis consultas</h2
        ><p
          v-if="!citas.length && !cargandoConsultas && !errorConsultas"
          class="hs-muted"
          >Todavía no tienes consultas.</p
        ><div
          v-for="cita in citas"
          :key="cita.id"
          class="hs-section-gap"
          ><span class="hs-badge">{{ cita.estado.replace('_', ' ') }}</span
          ><p
            >{{ fecha(cita.inicio) }}<br />{{
              profesional ? cita.paciente_nombre : cita.profesional_nombre
            }}
            · {{ cita.costo }} créditos</p
          ><button
            class="hs-btn hs-btn-secondary"
            @click="abrir(cita.id)"
            >Abrir consulta #{{ cita.id }}</button
          ></div
        ><ListaPaginadaEstado
          :cantidad="citas.length"
          :has-more="hayMasConsultas"
          :loading="cargandoConsultas"
          :error="errorConsultas"
          nombre="consultas"
          @mas="listaConsultas.cargarMas"
          @reintentar="listaConsultas.reintentar" /></article></div
    ><article
      v-if="detalle"
      class="hs-card hs-section-gap"
      ><header class="hs-page-head"
        ><div
          ><h2>Consulta #{{ detalle.id }}</h2
          ><p>{{ fecha(detalle.inicio) }} · {{ detalle.estado.replace('_', ' ') }}</p></div
        ><button
          class="hs-btn hs-btn-secondary"
          @click="cerrarVista"
          >Cerrar vista</button
        ></header
      ><button
        v-if="profesional && detalle.estado === 'confirmada'"
        class="hs-btn"
        :disabled="ocupado"
        @click="actuar('iniciar')"
        >Iniciar atención en el horario reservado</button
      ><template v-if="detalle.estado === 'en_curso'"
        ><p
          v-if="!profesional"
          class="hs-notice"
          >El permiso de métricas solo aplica a esta consulta y puedes revocarlo durante la
          atención.</p
        ><button
          v-if="!profesional"
          class="hs-btn hs-btn-secondary"
          :disabled="ocupado"
          @click="actuar('consentimiento', { otorgado: !detalle.consentimiento })"
          >{{
            detalle.consentimiento
              ? 'Revocar acceso a mis métricas'
              : 'Autorizar acceso a mis métricas'
          }}</button
        ><p
          v-else
          class="hs-muted"
          >{{
            detalle.consentimiento
              ? 'Paciente autorizó métricas durante esta atención.'
              : 'Sin consentimiento para consultar métricas.'
          }}</p
        ><button
          v-if="profesional && detalle.consentimiento"
          class="hs-btn hs-btn-secondary"
          @click="verMetricas"
          >Consultar métricas autorizadas</button
        ><div
          v-if="metricas.length"
          class="hs-pre"
          ><p
            v-for="m in metricas"
            :key="m.id"
            >{{ m.tipo }}: {{ m.valor }} {{ m.unidad }} · {{ fecha(m.tomada_en) }}</p
          ></div
        ></template
      ><h3 class="hs-section-gap">Conversación</h3
      ><p
        v-if="!detalle.mensajes.length"
        class="hs-muted"
        >Todavía no hay mensajes.</p
      ><div
        v-for="m in detalle.mensajes"
        :key="m.id"
        class="hs-notice"
        style="white-space: pre-wrap"
        ><strong>{{ m.autor }}</strong> <span class="hs-help">{{ fecha(m.creado_en) }}</span
        ><p>{{ m.texto }}</p></div
      ><form
        v-if="detalle.estado === 'en_curso'"
        @submit.prevent="enviar"
        ><label class="hs-field"
          >Mensaje<textarea
            v-model="texto"
            class="hs-input"
            maxlength="4000"
            required
            @input="claveMensaje = null"
          ></textarea></label
        ><button
          class="hs-btn"
          :disabled="ocupado || !texto.trim()"
          >Enviar mensaje</button
        ></form
      ><form
        v-if="profesional && detalle.estado === 'en_curso'"
        class="hs-section-gap"
        @submit.prevent="actuar('cerrar', { diagnostico, notas })"
        ><h3>Finalizar atención</h3
        ><label class="hs-field"
          >Diagnóstico resumido ficticio<textarea
            v-model="diagnostico"
            class="hs-input"
            minlength="5"
            maxlength="2000"
            required
          ></textarea></label
        ><label class="hs-field"
          >Notas clínicas ficticias<textarea
            v-model="notas"
            class="hs-input"
            minlength="5"
            maxlength="10000"
            required
          ></textarea></label
        ><button
          class="hs-btn"
          :disabled="ocupado"
          >Guardar y finalizar consulta</button
        ></form
      ><div
        v-if="detalle.estado === 'finalizada'"
        class="hs-section-gap"
        ><h3>Diagnóstico resumido</h3><p style="white-space: pre-wrap">{{ detalle.diagnostico }}</p
        ><h3>Notas clínicas</h3><p style="white-space: pre-wrap">{{ detalle.notas }}</p></div
      ></article
    ></section
  >
</template>
