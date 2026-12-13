import { reactive } from 'vue';
import { api } from './api';

export const sesion = reactive({
  usuario: null,
  async cargar() {
    try {
      this.usuario = (await api('/auth/yo')).usuario;
    } catch (error) {
      if (error.estado !== 401) throw error;
      this.usuario = null;
    }
  },
  iniciar(usuario) {
    this.usuario = usuario;
  },
  async salir() {
    await api('/auth/salir', { metodo: 'POST' });
    this.usuario = null;
  },
  activa() {
    return this.usuario !== null;
  },
});
