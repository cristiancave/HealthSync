<script setup>
import { onMounted, ref } from 'vue';
import { api } from '@/api';
const datos = ref(null),
  error = ref(''),
  mensaje = ref(''),
  cargando = ref(true),
  ocupado = ref(false),
  identificador = ref('Mi wearable simulado'),
  dias = ref(1),
  tipo = ref('');
const nombres = {
  'heart-rate': 'Frecuencia cardíaca',
  'step-count': 'Pasos diarios',
  'oxygen-saturation': 'Oxígeno en sangre',
  'sleep-duration': 'Horas de sueño',
};
async function cargar() {
  datos.value = await api('/wearables');
}
onMounted(async () => {
  try {
    await cargar();
  } catch (e) {
    error.value = e.message;
  } finally {
    cargando.value = false;
  }
});
async function operar(ruta, cuerpo) {
  ocupado.value = true;
  error.value = '';
  mensaje.value = '';
  try {
    const r = await api(ruta, { metodo: 'POST', cuerpo });
    mensaje.value =
      r.importadas !== undefined
        ? `${r.importadas} lecturas nuevas; ${r.omitidas} ya estaban guardadas.`
        : 'Dispositivo vinculado.';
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
        ><p class="hs-eyebrow">Tu perfil de salud</p><h1>Dispositivo y métricas</h1
        ><p class="hs-muted"
          >Datos ficticios importados del simulador. No son mediciones reales ni una interpretación
          médica.</p
        ></div
      ></header
    ><p
      v-if="cargando"
      class="hs-loading"
      role="status"
      >Cargando métricas…</p
    ><p
      v-if="error"
      class="hs-notice hs-notice-error"
      role="alert"
      >{{ error }}</p
    ><p
      v-if="mensaje"
      class="hs-notice hs-notice-success"
      role="status"
      >{{ mensaje }}</p
    ><div
      v-if="datos"
      class="hs-grid"
      ><article class="hs-card"
        ><h2>Tu dispositivo simulado</h2
        ><form
          v-if="!datos.dispositivo"
          @submit.prevent="operar('/wearables', { identificador })"
          ><label class="hs-field"
            >Nombre<input
              v-model="identificador"
              class="hs-input"
              minlength="2"
              maxlength="80"
              required /></label
          ><button
            class="hs-btn"
            :disabled="ocupado"
            >Vincular dispositivo</button
          ></form
        ><template v-else
          ><p
            ><strong>{{ datos.dispositivo.identificador }}</strong></p
          ><form @submit.prevent="operar('/wearables/importar', { dias })"
            ><label class="hs-field"
              >Días a importar<input
                v-model.number="dias"
                class="hs-input"
                type="number"
                min="1"
                max="30"
                step="1"
                required /></label
            ><button
              class="hs-btn"
              :disabled="ocupado"
              >{{ ocupado ? 'Importando…' : 'Importar métricas' }}</button
            ></form
          ><p class="hs-help hs-section-gap"
            >La importación conserva las lecturas existentes sin duplicarlas.</p
          ></template
        ></article
      ><article class="hs-card"
        ><h2>Historial de métricas</h2
        ><label class="hs-field"
          >Métrica<select
            v-model="tipo"
            class="hs-input"
            ><option value="">Todas</option
            ><option
              v-for="(nombre, clave) in nombres"
              :key="clave"
              :value="clave"
              >{{ nombre }}</option
            ></select
          ></label
        ><p
          v-if="!datos.metricas.length"
          class="hs-muted"
          >Importa métricas para comenzar.</p
        ><div style="max-height: 580px; overflow: auto"
          ><p
            v-for="m in datos.metricas.filter((m) => !tipo || m.tipo === tipo)"
            :key="m.id"
            ><strong>{{ nombres[m.tipo] }}</strong
            >: {{ m.valor }} {{ m.unidad }}<br /><span class="hs-help">{{
              fecha(m.tomada_en)
            }}</span></p
          ></div
        ><p class="hs-help">Se muestran las últimas 500 lecturas.</p></article
      ></div
    ></section
  >
</template>
