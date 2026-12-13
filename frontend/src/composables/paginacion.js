import { ref } from 'vue';
import { api } from '@/api';

export function crearListaPaginada() {
  const items = ref([]);
  const hasMore = ref(false);
  const loading = ref(false);
  const error = ref('');
  let cursor = null;
  let rutaActual = '';
  let generacion = 0;
  let activa = true;
  let reintentarPrimera = true;

  async function cargar(primera) {
    const version = generacion;
    const ruta = rutaActual;
    const parametros = new URLSearchParams({ limit: '20' });
    if (!primera && cursor !== null) parametros.set('cursor', cursor);
    loading.value = true;
    error.value = '';
    reintentarPrimera = primera;
    try {
      const pagina = await api(`${ruta}${ruta.includes('?') ? '&' : '?'}${parametros}`);
      if (!activa || version !== generacion) return false;
      const anteriores = primera ? [] : items.value;
      items.value = [
        ...new Map([...anteriores, ...pagina.items].map((item) => [item.id, item])).values(),
      ];
      cursor = pagina.next_cursor;
      hasMore.value = pagina.has_more;
      return pagina;
    } catch (e) {
      if (activa && version === generacion) error.value = e.message;
      return false;
    } finally {
      if (activa && version === generacion) loading.value = false;
    }
  }

  function reiniciar(ruta) {
    if (!activa) return Promise.resolve(false);
    generacion++;
    if (ruta !== rutaActual) {
      items.value = [];
      cursor = null;
      hasMore.value = false;
    }
    rutaActual = ruta;
    return cargar(true);
  }

  function cargarMas() {
    if (!activa || loading.value || !hasMore.value) return Promise.resolve(false);
    return cargar(false);
  }

  function reintentar() {
    if (!activa || loading.value) return Promise.resolve(false);
    return cargar(reintentarPrimera);
  }

  function invalidar() {
    generacion++;
    loading.value = false;
    error.value = '';
  }

  function destruir() {
    activa = false;
    invalidar();
  }

  return { items, hasMore, loading, error, reiniciar, cargarMas, reintentar, invalidar, destruir };
}
