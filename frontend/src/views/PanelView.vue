<script setup>
import { onMounted, ref } from 'vue';
import { api } from '@/api';
import { sesion } from '@/sesion';
import HealthIcon from '@/components/HealthIcon.vue';
const cuenta = ref(null);
const nombre = ref('');
const mensaje = ref('');
const error = ref('');
const cargando = ref(true);
const guardando = ref(false);
const consultando = ref(false);
const errorMuestras = ref('');
const resultado = ref(null);
const roles = { paciente: 'Paciente', profesional: 'Profesional', admin: 'Administración' };
async function cargar() {
  cargando.value = true;
  error.value = '';
  try {
    cuenta.value = (await api(`/cuentas/${sesion.usuario.id}`)).cuenta;
    nombre.value = cuenta.value.nombre;
  } catch (e) {
    error.value = e.message;
  } finally {
    cargando.value = false;
  }
}
async function guardarPerfil() {
  if (guardando.value) return;
  mensaje.value = '';
  error.value = '';
  guardando.value = true;
  try {
    cuenta.value = (
      await api(`/cuentas/${sesion.usuario.id}`, {
        metodo: 'PUT',
        cuerpo: { nombre: nombre.value },
      })
    ).cuenta;
    sesion.iniciar({ ...sesion.usuario, nombre: cuenta.value.nombre });
    mensaje.value = 'Tu nombre se actualizó correctamente.';
  } catch (e) {
    error.value = e.message;
  } finally {
    guardando.value = false;
  }
}
async function probarApiExterna() {
  if (consultando.value) return;
  consultando.value = true;
  errorMuestras.value = '';
  resultado.value = null;
  try {
    resultado.value = await api('/ejemplo/api-externa');
  } catch (e) {
    errorMuestras.value = e.message;
  } finally {
    consultando.value = false;
  }
}
onMounted(cargar);
</script>
<template>
  <section
    ><p class="hs-eyebrow">Tu espacio en HealthSync</p
    ><h1 class="hs-profile-name">{{ cuenta ? `Hola, ${cuenta.nombre}` : 'Mi espacio' }}</h1
    ><p class="hs-muted">Gestiona los datos de tu cuenta.</p
    ><p
      v-if="cargando"
      role="status"
      class="hs-loading"
      >Cargando tu perfil…</p
    ><p
      v-if="error"
      role="alert"
      class="hs-notice hs-notice-error"
      >{{ error }}</p
    ><button
      v-if="!cargando && !cuenta"
      class="hs-btn hs-btn-secondary"
      @click="cargar"
      >Volver a intentar</button
    >
    <div
      v-if="cuenta"
      class="hs-grid"
      ><section
        class="hs-card"
        aria-labelledby="perfil-titulo"
        ><div
          class="hs-actions"
          style="justify-content: space-between; margin-bottom: 20px"
          ><span class="hs-icon"><HealthIcon name="user" /></span
          ><span class="hs-badge">{{ roles[cuenta.rol] || cuenta.rol }}</span></div
        ><h2 id="perfil-titulo">Mi perfil</h2
        ><dl class="hs-data"
          ><div
            ><dt>Correo electrónico</dt><dd>{{ cuenta.email }}</dd></div
          ><div><dt>Estado de la cuenta</dt><dd>Activa</dd></div></dl
        ><form
          @submit.prevent="guardarPerfil"
          :aria-busy="guardando"
          ><label
            class="hs-field"
            for="nombre-perfil"
            >Nombre completo<input
              id="nombre-perfil"
              v-model="nombre"
              required
              minlength="2"
              maxlength="120"
              class="hs-input"
              autocomplete="name"
              :disabled="guardando" /></label
          ><p
            v-if="mensaje"
            role="status"
            class="hs-notice hs-notice-success"
            >{{ mensaje }}</p
          ><button
            class="hs-btn"
            :disabled="guardando"
            >{{ guardando ? 'Guardando…' : 'Guardar cambios' }}</button
          ></form
        ></section
      >
      <section
        class="hs-card"
        aria-labelledby="siguiente-titulo"
        ><span
          class="hs-icon hs-icon-lavender"
          style="margin-bottom: 20px"
          ><HealthIcon :name="cuenta.rol === 'admin' ? 'document' : 'search'" /></span
        ><h2 id="siguiente-titulo">{{
          cuenta.rol === 'admin'
            ? 'Solicitudes profesionales'
            : cuenta.rol === 'profesional'
              ? 'Tu atención profesional'
              : 'Tu seguimiento de salud'
        }}</h2
        ><p class="hs-muted">{{
          cuenta.rol === 'admin'
            ? 'Revisa tarjetas ficticias y registra la aprobación o el rechazo de solicitudes.'
            : cuenta.rol === 'profesional'
              ? 'Publica tu disponibilidad, atiende consultas escritas y consulta el historial de tus pacientes asignados.'
              : 'Importa tus métricas, agenda consultas escritas y configura alertas con los permisos que decidas.'
        }}</p
        ><div class="hs-actions"
          ><RouterLink
            v-if="cuenta.rol === 'admin'"
            class="hs-btn hs-btn-secondary"
            to="/admin"
            >Revisar solicitudes<HealthIcon name="arrow" /></RouterLink
          ><template v-else
            ><RouterLink
              class="hs-btn hs-btn-secondary"
              to="/consultas"
              >{{
                cuenta.rol === 'profesional' ? 'Disponibilidad y consultas' : 'Mis consultas'
              }}</RouterLink
            ><RouterLink
              v-if="cuenta.rol === 'paciente'"
              class="hs-btn hs-btn-secondary"
              to="/wearables"
              >Dispositivo y métricas</RouterLink
            ><RouterLink
              v-if="cuenta.rol === 'paciente'"
              class="hs-btn hs-btn-secondary"
              to="/alertas"
              >Mis alertas</RouterLink
            ><RouterLink
              class="hs-btn hs-btn-secondary"
              to="/referidos"
              >Referidos y premium</RouterLink
            ></template
          ><RouterLink
            class="hs-btn hs-btn-secondary"
            to="/creditos"
            >Créditos y transferencias</RouterLink
          ></div
        ><p class="hs-help hs-section-gap"
          >Utiliza únicamente información ficticia. Los créditos de esta demostración no representan
          dinero real.</p
        ></section
      ></div
    >
    <section
      v-if="cuenta"
      class="hs-card hs-section-gap"
      aria-labelledby="muestras-titulo"
      ><span class="hs-badge">Demostración</span
      ><h2
        id="muestras-titulo"
        class="hs-section-gap"
        >Muestras simuladas de salud</h2
      ><p class="hs-muted"
        >Comprueba la conexión con el simulador. Estos datos son ficticios, no se guardan en tu
        perfil y no son una evaluación médica.</p
      ><button
        class="hs-btn hs-btn-secondary"
        :disabled="consultando"
        @click="probarApiExterna"
        >{{ consultando ? 'Consultando…' : 'Consultar muestras de demostración' }}</button
      ><p
        v-if="consultando"
        role="status"
        class="hs-loading"
        >Consultando el simulador…</p
      ><p
        v-if="errorMuestras"
        role="alert"
        class="hs-notice hs-notice-error"
        >{{ errorMuestras }}</p
      ><details
        v-if="resultado"
        class="hs-section-gap"
        open
        ><summary>Respuesta del simulador</summary
        ><pre class="hs-pre">{{ JSON.stringify(resultado, null, 2) }}</pre>
      </details></section
    >
  </section>
</template>
