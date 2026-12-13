<script setup>
import { onMounted, ref } from 'vue';
import { api } from '@/api';
const datos = ref(null),
  cargando = ref(true),
  error = ref(''),
  ocupado = ref(false),
  mensaje = ref(''),
  destinatario = ref(''),
  importe = ref('');
let clave = null;
async function transferir() {
  ocupado.value = true;
  error.value = '';
  mensaje.value = '';
  clave ||= crypto.randomUUID();
  try {
    const r = await api('/creditos/transferir', {
      metodo: 'POST',
      cuerpo: {
        destinatario: destinatario.value,
        importe: importe.value,
        clave_idempotencia: clave,
      },
    });
    clave = null;
    mensaje.value = `Transferencia #${r.operacion_id} confirmada: ${r.importe} créditos a ${r.destinatario}.`;
    destinatario.value = '';
    importe.value = '';
    datos.value = await api('/creditos');
  } catch (e) {
    error.value = e.message;
  } finally {
    ocupado.value = false;
  }
}
const etiquetas = {
  saldo_inicial: 'Créditos ficticios de demostración',
  consulta: 'Pago de consulta',
  transferencia: 'Transferencia',
};
onMounted(async () => {
  try {
    datos.value = await api('/creditos');
  } catch (e) {
    error.value = e.message;
  } finally {
    cargando.value = false;
  }
});
</script>
<template>
  <section>
    <header class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Tu billetera</p><h1>Créditos</h1
        ><p class="hs-muted"
          >Consulta tu saldo y el registro de movimientos. Los créditos son ficticios y no
          representan dinero real.</p
        ></div
      ></header
    >
    <p
      v-if="cargando"
      role="status"
      class="hs-loading"
      >Consultando saldo…</p
    ><p
      v-if="error"
      role="alert"
      class="hs-notice hs-notice-error"
      >{{ error }}</p
    >
    <p
      v-if="mensaje"
      role="status"
      class="hs-notice hs-notice-success"
      >{{ mensaje }}</p
    >
    <div
      v-if="datos"
      class="hs-grid"
    >
      <article class="hs-card"
        ><h2>Saldo disponible</h2
        ><p style="font-size: 36px; font-weight: 600">{{ datos.saldo }} créditos</p
        ><p class="hs-muted"
          >Los registros nuevos comienzan en cero. Las cuentas de prueba reciben una asignación
          inicial única de 100 créditos.</p
        ></article
      >
      <article class="hs-card"
        ><h2>Transferir créditos</h2
        ><form @submit.prevent="transferir"
          ><label class="hs-field"
            >Correo del destinatario<input
              v-model="destinatario"
              class="hs-input"
              type="email"
              maxlength="254"
              required
              @input="clave = null" /></label
          ><label class="hs-field"
            >Importe de créditos<input
              v-model="importe"
              class="hs-input"
              type="number"
              min="0.01"
              max="1000000000"
              step="0.01"
              required
              @input="clave = null" /></label
          ><button
            class="hs-btn"
            :disabled="ocupado"
            >{{ ocupado ? 'Confirmando…' : 'Confirmar transferencia' }}</button
          ><p class="hs-help hs-section-gap"
            >Revisa el destinatario y el importe antes de confirmar. Las transferencias se registran
            de forma inmediata.</p
          ></form
        ></article
      >
      <article class="hs-card"
        ><h2>Movimientos recientes</h2
        ><p
          v-if="!datos.movimientos.length"
          class="hs-muted"
          >Todavía no tienes movimientos.</p
        ><div
          v-for="movimiento in datos.movimientos"
          :key="movimiento.id"
          class="hs-section-gap"
          ><strong>{{ etiquetas[movimiento.tipo] || movimiento.tipo }}</strong
          ><p
            >{{ Number(movimiento.importe) > 0 ? '+' : '' }}{{ movimiento.importe }} créditos ·
            saldo {{ movimiento.saldo_resultante }}<br /><span class="hs-help"
              >Operación #{{ movimiento.operacion_id }}</span
            ></p
          ></div
        ></article
      >
    </div>
  </section>
</template>
