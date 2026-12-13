<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { api } from '@/api';
import { sesion } from '@/sesion';
import HealthIcon from '@/components/HealthIcon.vue';
const router = useRouter();
const email = ref('');
const password = ref('');
const error = ref('');
const enviando = ref(false);
async function ingresar() {
  if (enviando.value) return;
  error.value = '';
  enviando.value = true;
  try {
    const datos = await api('/auth/ingresar', {
      metodo: 'POST',
      cuerpo: { email: email.value, password: password.value },
    });
    sesion.iniciar(datos.usuario);
    await router.push({ name: datos.usuario.rol === 'admin' ? 'admin' : 'panel' });
  } catch (e) {
    error.value = e.message;
  } finally {
    enviando.value = false;
  }
}
</script>
<template>
  <div class="hs-auth-layout"
    ><aside class="hs-story"
      ><p class="hs-eyebrow">Bienvenido de nuevo</p><h1>Tu espacio.<br />A tu ritmo.</h1
      ><p>Ingresa para consultar y gestionar tu perfil en HealthSync.</p
      ><div class="hs-promise"
        ><span class="hs-icon"><HealthIcon name="lock" /></span
        ><div
          ><strong>Un acceso personal</strong
          ><p>Usa el correo con el que creaste tu cuenta.</p></div
        ></div
      ></aside
    >
    <section
      class="hs-card"
      aria-labelledby="ingreso-titulo"
      ><h2 id="ingreso-titulo">Ingresa a HealthSync</h2
      ><p class="hs-muted hs-small">Qué bueno tenerte de vuelta.</p
      ><form
        @submit.prevent="ingresar"
        :aria-busy="enviando"
        ><label
          class="hs-field"
          for="email"
          >Correo electrónico<input
            id="email"
            v-model="email"
            required
            type="email"
            maxlength="254"
            class="hs-input"
            autocomplete="username"
            placeholder="nombre@ejemplo.test"
            :disabled="enviando" /></label
        ><label
          class="hs-field"
          for="password"
          >Contraseña<input
            id="password"
            v-model="password"
            required
            type="password"
            maxlength="128"
            class="hs-input"
            autocomplete="current-password"
            :disabled="enviando" /></label
        ><p
          v-if="error"
          role="alert"
          class="hs-notice hs-notice-error"
          >{{ error }}</p
        ><button
          class="hs-btn"
          :disabled="enviando"
          ><span
            v-if="enviando"
            class="hs-spinner"
            aria-hidden="true"
          ></span
          >{{ enviando ? 'Ingresando…' : 'Ingresar'
          }}<HealthIcon
            v-if="!enviando"
            name="arrow" /></button
        ><p class="hs-small hs-muted hs-section-gap"
          >¿Es tu primera visita? <RouterLink to="/registro">Crea tu cuenta</RouterLink></p
        ></form
      ><p class="hs-help"
        >Si tu cuenta profesional está pendiente, podrás ingresar cuando termine la revisión de tu
        solicitud.</p
      ></section
    ></div
  >
</template>
