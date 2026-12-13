<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { isNavigationFailure, NavigationFailureType } from 'vue-router';
import HealthIcon from '@/components/HealthIcon.vue';
import ListaPaginadaEstado from '@/components/ListaPaginadaEstado.vue';
import { crearListaPaginada } from '@/composables/paginacion';
const route = useRoute();
const router = useRouter();
const termino = ref(typeof route.query.q === 'string' ? route.query.q : '');
const buscado = ref('');
const esperandoBusqueda = ref(false);
const lista = crearListaPaginada();
const { items: resultados, hasMore, loading: cargando, error } = lista;
let temporizador;
let montado = true;
let busqueda = 0;
let falloNavegacion = false;
function programarBusqueda() {
  clearTimeout(temporizador);
  busqueda++;
  esperandoBusqueda.value = true;
  lista.invalidar();
  temporizador = setTimeout(buscar, 300);
}
async function buscar() {
  clearTimeout(temporizador);
  const version = ++busqueda;
  const valor = termino.value.trim();
  esperandoBusqueda.value = true;
  falloNavegacion = false;
  lista.invalidar();
  try {
    const navegacion = await router.replace({ query: valor ? { q: valor } : {} });
    if (!montado || version !== busqueda) return;
    if (navegacion && !isNavigationFailure(navegacion, NavigationFailureType.duplicated)) {
      throw new Error('No fue posible actualizar la búsqueda. Vuelve a intentarlo.');
    }
    buscado.value = valor;
    await lista.reiniciar(`/directorio?q=${encodeURIComponent(valor)}`);
  } catch (e) {
    if (montado && version === busqueda) {
      falloNavegacion = true;
      error.value = e.message;
    }
  } finally {
    if (montado && version === busqueda) esperandoBusqueda.value = false;
  }
}
function reintentarBusqueda() {
  return falloNavegacion ? buscar() : lista.reintentar();
}
onMounted(buscar);
onUnmounted(() => {
  montado = false;
  busqueda++;
  clearTimeout(temporizador);
  lista.destruir();
});
</script>
<template>
  <section aria-labelledby="directorio-titulo">
    <div class="hs-page-head"
      ><div
        ><p class="hs-eyebrow">Personas que acompañan</p
        ><h1 id="directorio-titulo">Profesionales</h1
        ><p class="hs-muted">Encuentra los perfiles profesionales activos de HealthSync.</p></div
      ><span class="hs-badge">Directorio</span></div
    >
    <form
      class="hs-search"
      @submit.prevent="buscar"
      ><label
        class="hs-field"
        for="buscar"
        >Buscar por nombre<input
          id="buscar"
          v-model="termino"
          maxlength="120"
          class="hs-input"
          placeholder="Nombre del profesional"
          @input="programarBusqueda" /></label
      ><button class="hs-btn"><HealthIcon name="search" />Buscar</button></form
    >
    <p
      v-if="buscado"
      class="hs-small hs-muted"
      >Resultados para «{{ buscado }}»</p
    >
    <div class="hs-card-grid"
      ><article
        v-for="cuenta in resultados"
        :key="cuenta.id"
        class="hs-card"
        ><div class="hs-professional-head"
          ><span class="hs-icon hs-icon-lavender"><HealthIcon name="user" /></span
          ><div
            ><h2>{{ cuenta.nombre }}</h2
            ><span class="hs-badge">Cuenta activa</span></div
          ></div
        ><p class="hs-small hs-muted">Profesional de salud</p></article
      ><div
        v-if="!cargando && !esperandoBusqueda && !error && !resultados.length"
        class="hs-empty"
        ><span class="hs-icon"><HealthIcon name="search" /></span><h2>No encontramos perfiles</h2
        ><p class="hs-muted">{{
          buscado
            ? 'Prueba con otro nombre o elimina el filtro.'
            : 'Los profesionales aparecerán aquí cuando sus cuentas estén activas.'
        }}</p></div
      ></div
    >
    <ListaPaginadaEstado
      :cantidad="resultados.length"
      :has-more="hasMore"
      :loading="cargando || esperandoBusqueda"
      :error="error"
      nombre="perfiles"
      @mas="lista.cargarMas"
      @reintentar="reintentarBusqueda"
    />
    <p class="hs-help hs-section-gap"
      >Entorno académico con datos ficticios. Una cuenta activa no representa una acreditación
      médica real.</p
    >
  </section>
</template>
