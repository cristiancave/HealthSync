<script setup>
import { onMounted, ref } from 'vue';
import { api } from '@/api';
const datos = ref(null),
  cargando = ref(true),
  ocupado = ref(false),
  error = ref(''),
  mensaje = ref('');
let clave = null;
function fecha(valor) {
  return valor
    ? new Date(valor).toLocaleString('es-CO', { timeZone: 'America/Bogota' })
    : 'Sin suscripción';
}
async function cargar() {
  datos.value = await api('/referidos');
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
async function canjear() {
  error.value = '';
  mensaje.value = '';
  ocupado.value = true;
  clave ||= crypto.randomUUID();
  try {
    const resultado = await api('/referidos/canjear', {
      metodo: 'POST',
      cuerpo: { clave_idempotencia: clave },
    });
    clave = null;
    mensaje.value = `Canje confirmado. Premium vigente hasta ${fecha(resultado.premium_hasta)}.`;
    await cargar();
  } catch (e) {
    error.value = e.message;
  } finally {
    ocupado.value = false;
  }
}
</script>
<template>
  <section>
    <header class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Tu comunidad</p><h1>Referidos y premium</h1
        ><p class="hs-muted"
          >Comparte tu código. Los puntos se acreditan una sola vez cuando la persona completa su
          registro.</p
        ></div
      ></header
    >
    <p
      v-if="cargando"
      class="hs-loading"
      role="status"
      >Cargando tus puntos…</p
    >
    <p
      v-if="error"
      class="hs-notice hs-notice-error"
      role="alert"
      >{{ error }}</p
    >
    <p
      v-if="mensaje"
      class="hs-notice hs-notice-success"
      role="status"
      >{{ mensaje }}</p
    >
    <div
      v-if="datos"
      class="hs-grid"
    >
      <article class="hs-card"
        ><h2>Tu código</h2
        ><p
          class="hs-eyebrow"
          style="font-size: 24px"
          >{{ datos.codigo }}</p
        ><p>Recibes {{ datos.valor_referido }} puntos por cada registro completado con tu código.</p
        ><p class="hs-small hs-muted"
          >Comparte únicamente el código. Las personas referidas conservan la privacidad de sus
          datos.</p
        ></article
      >
      <article class="hs-card"
        ><h2>{{ datos.puntos }} puntos disponibles</h2
        ><span class="hs-badge">{{
          datos.premium_activo ? 'Premium activo' : 'Cuenta estándar'
        }}</span
        ><p class="hs-section-gap">Vigencia: {{ fecha(datos.premium_hasta) }}</p
        ><p
          >Canjea {{ datos.costo_premium }} puntos por {{ datos.dias_premium }} días premium. Si ya
          tienes premium, se extiende tu vigencia.</p
        ><button
          class="hs-btn"
          :disabled="ocupado || datos.puntos < datos.costo_premium"
          @click="canjear"
          >{{ ocupado ? 'Confirmando…' : 'Canjear puntos' }}</button
        ><p class="hs-help hs-section-gap"
          >Todas las funciones de salud están disponibles también sin premium.</p
        ></article
      >
      <article class="hs-card"
        ><h2>Registros referidos</h2
        ><p
          v-if="!datos.referidos.length"
          class="hs-muted"
          >Todavía no tienes registros referidos.</p
        ><p
          v-for="referido in datos.referidos"
          :key="referido.id"
          >Registro #{{ referido.id }} · +{{ referido.puntos }} puntos</p
        ></article
      >
      <article class="hs-card"
        ><h2>Movimientos de puntos</h2
        ><p
          v-if="!datos.movimientos.length"
          class="hs-muted"
          >Sin movimientos.</p
        ><p
          v-for="(movimiento, i) in datos.movimientos"
          :key="i"
          >{{
            movimiento.tipo === 'semilla_demostracion'
              ? 'Puntos ficticios de demostración'
              : movimiento.tipo === 'referido'
                ? 'Registro referido'
                : 'Canje premium'
          }}: {{ movimiento.puntos > 0 ? '+' : '' }}{{ movimiento.puntos }} · saldo
          {{ movimiento.saldo_resultante }}</p
        ></article
      >
    </div>
  </section>
</template>
