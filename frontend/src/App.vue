<script setup>
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { sesion } from '@/sesion';
import { api } from '@/api';
import HealthIcon from '@/components/HealthIcon.vue';
const router = useRouter();
const nombreCaso = ref('HealthSync');
const saliendo = ref(false);
const error = ref('');
const roles = { paciente: 'Paciente', profesional: 'Profesional', admin: 'Administración' };
onMounted(async () => {
  try {
    nombreCaso.value = (await api('/config')).nombre;
  } catch {}
});
async function salir() {
  saliendo.value = true;
  error.value = '';
  try {
    await sesion.salir();
    await router.push({ name: 'inicio' });
  } catch (e) {
    error.value = e.message;
  } finally {
    saliendo.value = false;
  }
}
</script>
<template>
  <a
    class="hs-skip"
    href="#contenido"
    >Saltar al contenido</a
  >
  <header class="hs-header"
    ><nav
      class="hs-navigation hs-wrap"
      aria-label="Navegación principal"
    >
      <RouterLink
        class="hs-brand"
        to="/"
        ><span class="hs-mark"><HealthIcon /></span>{{ nombreCaso }}</RouterLink
      >
      <div class="hs-navlinks">
        <RouterLink
          class="hs-navlink"
          to="/directorio"
          >Profesionales</RouterLink
        >
        <RouterLink
          v-if="sesion.usuario"
          class="hs-navlink"
          to="/panel"
          >{{ sesion.usuario.rol === 'admin' ? 'Mi cuenta' : 'Mi espacio' }}</RouterLink
        >
        <RouterLink
          v-if="sesion.usuario?.rol === 'admin'"
          class="hs-navlink"
          to="/admin"
          >Solicitudes</RouterLink
        >
        <RouterLink
          v-if="['paciente', 'profesional'].includes(sesion.usuario?.rol)"
          class="hs-navlink"
          to="/consultas"
          >Consultas</RouterLink
        >
        <RouterLink
          v-if="sesion.usuario?.rol === 'paciente'"
          class="hs-navlink"
          to="/wearables"
          >Mi dispositivo</RouterLink
        >
        <RouterLink
          v-if="sesion.usuario?.rol === 'paciente'"
          class="hs-navlink"
          to="/alertas"
          >Alertas</RouterLink
        >
        <RouterLink
          v-if="['paciente', 'profesional'].includes(sesion.usuario?.rol)"
          class="hs-navlink"
          to="/referidos"
          >Referidos</RouterLink
        >
        <RouterLink
          v-if="sesion.usuario"
          class="hs-navlink"
          to="/creditos"
          >Créditos</RouterLink
        >
      </div>
      <div
        v-if="sesion.usuario"
        class="hs-user"
        ><span class="hs-user-name"
          >{{ sesion.usuario.nombre
          }}<span class="hs-role-label">{{
            roles[sesion.usuario.rol] || sesion.usuario.rol
          }}</span></span
        ><button
          class="hs-btn hs-btn-secondary"
          :disabled="saliendo"
          @click="salir"
          >{{ saliendo ? 'Saliendo…' : 'Salir' }}</button
        ></div
      >
      <div
        v-else
        class="hs-actions"
        ><RouterLink
          class="hs-btn hs-btn-link"
          to="/ingresar"
          >Ingresar</RouterLink
        ><RouterLink
          class="hs-btn"
          to="/registro"
          >Crear cuenta</RouterLink
        ></div
      >
    </nav></header
  >
  <main
    id="contenido"
    class="hs-main hs-wrap"
    tabindex="-1"
    ><p
      v-if="error"
      role="alert"
      class="hs-notice hs-notice-error"
      >{{ error }}</p
    ><RouterView
  /></main>
  <footer class="hs-footer"
    ><div class="hs-wrap"
      ><span>HealthSync · Un espacio para cuidarte</span
      ><span>Entorno académico · utiliza datos ficticios</span></div
    ></footer
  >
</template>
