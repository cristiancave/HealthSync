<script setup>
defineProps({
  cantidad: Number,
  hasMore: Boolean,
  loading: Boolean,
  error: String,
  nombre: { type: String, default: 'registros' },
});
defineEmits(['mas', 'reintentar']);
</script>
<template>
  <div
    class="hs-section-gap"
    :aria-busy="loading"
  >
    <p
      v-if="error"
      class="hs-notice hs-notice-error"
      role="alert"
      >{{ error }}
      <button
        type="button"
        class="hs-btn hs-btn-link"
        :disabled="loading"
        @click="$emit('reintentar')"
        >Volver a intentar</button
      ></p
    >
    <p
      class="hs-small hs-muted"
      role="status"
      >{{ loading ? 'Cargando…' : `${cantidad} ${nombre} cargados` }}</p
    >
    <button
      v-if="hasMore && !error"
      type="button"
      class="hs-btn hs-btn-secondary"
      :disabled="loading"
      @click="$emit('mas')"
      >{{ loading ? 'Cargando…' : 'Cargar más' }}</button
    >
  </div>
</template>
