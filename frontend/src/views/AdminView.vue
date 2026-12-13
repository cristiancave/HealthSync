<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import { crearListaPaginada } from '@/composables/paginacion';
import ListaPaginadaEstado from '@/components/ListaPaginadaEstado.vue';
import { api } from '@/api';
import HealthIcon from '@/components/HealthIcon.vue';
const estado = ref('pendiente');
const lista = crearListaPaginada();
const { items: solicitudes, loading: cargando, hasMore, error: errorLista } = lista;
const busqueda = ref('');
const esperandoBusqueda = ref(false);
let temporizador;
const motivos = ref({});
const error = ref('');
const mensaje = ref('');
const ocupado = ref(false);
const accionActual = ref('');
const cambio = ref(true);
const erroresMotivo = ref({});
const etiquetas = {
  pendiente: 'Pendiente',
  activo: 'Activa',
  rechazado: 'Rechazada',
  suspendido: 'Suspendida',
};
async function cargar() {
  clearTimeout(temporizador);
  esperandoBusqueda.value = false;
  await lista.reiniciar(
    `/admin/solicitudes?estado=${estado.value}&q=${encodeURIComponent(busqueda.value.trim())}`,
  );
}
function programarBusqueda() {
  clearTimeout(temporizador);
  esperandoBusqueda.value = true;
  lista.invalidar();
  temporizador = setTimeout(cargar, 300);
}
async function decidir(id, accion) {
  if (ocupado.value || cargando.value || esperandoBusqueda.value) return;
  if (accion === 'rechazar' && (!motivos.value[id] || motivos.value[id].trim().length < 5)) {
    erroresMotivo.value[id] = 'Explica el motivo con al menos 5 caracteres.';
    document.getElementById(`motivo-${id}`)?.focus();
    return;
  }
  ocupado.value = true;
  accionActual.value = `${id}-${accion}`;
  error.value = '';
  mensaje.value = '';
  erroresMotivo.value[id] = '';
  try {
    const resultado = await api(`/admin/solicitudes/${id}/${accion}`, {
      metodo: 'POST',
      cuerpo: accion === 'rechazar' ? { motivo: motivos.value[id] } : {},
    });
    cambio.value = resultado.cambio !== false;
    mensaje.value = resultado.mensaje;
    await cargar();
  } catch (e) {
    error.value = e.message;
  } finally {
    ocupado.value = false;
    accionActual.value = '';
  }
}
function fecha(valor) {
  if (!valor) return 'Sin registrar';
  const fecha = new Date(valor);
  return Number.isNaN(fecha.getTime())
    ? valor
    : fecha.toLocaleDateString('es-CO', { timeZone: 'UTC' });
}
onMounted(cargar);
onUnmounted(() => {
  clearTimeout(temporizador);
  lista.destruir();
});
</script>
<template>
  <section aria-labelledby="solicitudes-titulo"
    ><div class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Administración</p
        ><h1 id="solicitudes-titulo">Solicitudes profesionales</h1
        ><p class="hs-muted"
          >Revisa los datos y las tarjetas ficticias antes de registrar una decisión.</p
        ></div
      ><button
        class="hs-btn hs-btn-secondary"
        :disabled="cargando || ocupado"
        @click="cargar"
        >{{ cargando ? 'Actualizando…' : 'Actualizar solicitudes' }}</button
      ></div
    >
    <p class="hs-notice hs-small"
      >El robot aprueba automáticamente cada minuto las solicitudes técnicamente completas. Esto no
      acredita la identidad ni las credenciales médicas reales.</p
    >
    <label
      class="hs-field hs-admin-filter"
      for="estado"
      >Estado de la cuenta<select
        id="estado"
        v-model="estado"
        class="hs-input"
        :disabled="ocupado"
        @change="
          mensaje = '';
          cargar();
        "
        ><option value="pendiente">Pendientes</option
        ><option value="activo">Activas</option
        ><option value="rechazado">Rechazadas</option
        ><option value="suspendido">Suspendidas</option></select
      ></label
    >
    <label
      class="hs-field"
      for="buscar-solicitudes"
      >Buscar por nombre o correo<input
        id="buscar-solicitudes"
        v-model="busqueda"
        maxlength="120"
        class="hs-input"
        :disabled="ocupado"
        @input="programarBusqueda"
    /></label>
    <p
      v-if="error"
      role="alert"
      class="hs-notice hs-notice-error"
      >{{ error }} Puedes actualizar la lista para comprobar su estado actual.</p
    ><p
      v-if="mensaje"
      role="status"
      :class="['hs-notice', cambio ? 'hs-notice-success' : 'hs-notice-pending']"
      >{{ mensaje }}</p
    ><p
      v-if="cargando"
      role="status"
      class="hs-loading"
      >Cargando solicitudes…</p
    >
    <div
      class="hs-admin-list"
      :aria-busy="ocupado"
      ><div
        v-if="!solicitudes.length && !cargando && !errorLista && !esperandoBusqueda"
        class="hs-empty"
        ><span class="hs-icon"><HealthIcon name="document" /></span
        ><h2>No hay solicitudes en este estado</h2
        ><p class="hs-muted">Puedes consultar otro estado o actualizar la lista.</p></div
      >
      <article
        v-for="solicitud in solicitudes"
        :key="solicitud.id"
        class="hs-card"
        ><div class="hs-admin-card-head"
          ><div
            ><h2>{{ solicitud.nombre }}</h2
            ><p class="hs-muted hs-small">{{ solicitud.email }}</p></div
          ><span
            :class="[
              'hs-badge',
              solicitud.estado === 'pendiente'
                ? 'hs-badge-pending'
                : solicitud.estado === 'rechazado'
                  ? 'hs-badge-rejected'
                  : '',
            ]"
            >{{ etiquetas[solicitud.estado] || solicitud.estado }}</span
          ></div
        ><dl class="hs-data"
          ><div
            ><dt>Fecha de nacimiento</dt><dd>{{ fecha(solicitud.nacimiento) }}</dd></div
          ><div
            ><dt>Documento ficticio</dt
            ><dd>{{ solicitud.tiene_documento ? 'Adjunto' : 'Sin adjuntar' }}</dd></div
          ></dl
        ><a
          v-if="solicitud.tiene_documento"
          class="hs-btn hs-btn-secondary"
          :href="`/api/documentos-profesional/${solicitud.id}`"
          target="_blank"
          rel="noopener"
          ><HealthIcon name="document" />Abrir tarjeta ficticia<span class="hs-visually-hidden">
            de {{ solicitud.nombre }} en una pestaña nueva</span
          ></a
        ><p
          v-if="solicitud.motivo"
          class="hs-notice hs-notice-pending"
          >Motivo del rechazo: {{ solicitud.motivo }}</p
        >
        <div
          v-if="estado === 'pendiente'"
          class="hs-admin-review"
          ><section
            ><h3>Aprobar solicitud</h3
            ><p class="hs-muted hs-small">{{
              solicitud.completa
                ? 'Los datos y el documento cumplen los requisitos técnicos.'
                : 'Faltan datos o un documento válido. La aprobación no está disponible.'
            }}</p
            ><button
              class="hs-btn"
              :disabled="ocupado || esperandoBusqueda || !solicitud.completa"
              @click="decidir(solicitud.id, 'aprobar')"
              ><HealthIcon name="check" />{{
                accionActual === `${solicitud.id}-aprobar` ? 'Aprobando…' : 'Aprobar solicitud'
              }}</button
            ></section
          ><section
            ><h3>Rechazar solicitud</h3
            ><label
              class="hs-field"
              :for="`motivo-${solicitud.id}`"
              >Motivo del rechazo<textarea
                :id="`motivo-${solicitud.id}`"
                v-model="motivos[solicitud.id]"
                class="hs-input"
                minlength="5"
                maxlength="1000"
                :disabled="ocupado"
                :aria-invalid="!!erroresMotivo[solicitud.id]"
                :aria-describedby="`ayuda-motivo-${solicitud.id}`"
              ></textarea
              ><span
                :id="`ayuda-motivo-${solicitud.id}`"
                class="hs-help"
                >Escribe entre 5 y 1000 caracteres.</span
              ><span
                v-if="erroresMotivo[solicitud.id]"
                class="hs-field-error"
                role="alert"
                >{{ erroresMotivo[solicitud.id] }}</span
              ></label
            ><button
              class="hs-btn hs-btn-danger"
              :disabled="ocupado || esperandoBusqueda"
              @click="decidir(solicitud.id, 'rechazar')"
              >{{
                accionActual === `${solicitud.id}-rechazar` ? 'Rechazando…' : 'Rechazar solicitud'
              }}</button
            ></section
          ></div
        >
      </article></div
    ><ListaPaginadaEstado
      :cantidad="solicitudes.length"
      :has-more="hasMore"
      :loading="cargando || esperandoBusqueda"
      :error="errorLista"
      nombre="solicitudes"
      @mas="lista.cargarMas"
      @reintentar="lista.reintentar"
    />
  </section>
</template>
