import { createRouter, createWebHistory } from 'vue-router';
import { sesion } from '@/sesion';
import InicioView from '@/views/InicioView.vue';
import IngresarView from '@/views/IngresarView.vue';
import RegistroView from '@/views/RegistroView.vue';
import PanelView from '@/views/PanelView.vue';
import AdminView from '@/views/AdminView.vue';
import DirectorioView from '@/views/DirectorioView.vue';
import ReferidosView from '@/views/ReferidosView.vue';
import CreditosView from '@/views/CreditosView.vue';
import WearablesView from '@/views/WearablesView.vue';
import ConsultasView from '@/views/ConsultasView.vue';
import AlertasView from '@/views/AlertasView.vue';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'inicio', component: InicioView },
    { path: '/ingresar', name: 'ingresar', component: IngresarView },
    { path: '/registro', name: 'registro', component: RegistroView },
    { path: '/directorio', name: 'directorio', component: DirectorioView },
    { path: '/panel', name: 'panel', component: PanelView, meta: { requiereSesion: true } },
    {
      path: '/admin',
      name: 'admin',
      component: AdminView,
      meta: { requiereSesion: true, roles: ['admin'] },
    },
    {
      path: '/referidos',
      name: 'referidos',
      component: ReferidosView,
      meta: { requiereSesion: true, roles: ['paciente', 'profesional'] },
    },
    {
      path: '/creditos',
      name: 'creditos',
      component: CreditosView,
      meta: { requiereSesion: true },
    },
    {
      path: '/wearables',
      name: 'wearables',
      component: WearablesView,
      meta: { requiereSesion: true, roles: ['paciente'] },
    },
    {
      path: '/consultas',
      name: 'consultas',
      component: ConsultasView,
      meta: { requiereSesion: true, roles: ['paciente', 'profesional'] },
    },
    {
      path: '/alertas',
      name: 'alertas',
      component: AlertasView,
      meta: { requiereSesion: true, roles: ['paciente'] },
    },
  ],
});

router.beforeEach(async (destino) => {
  try {
    await sesion.cargar();
  } catch {
    return false;
  }
  if (!destino.meta.requiereSesion) return true;
  if (!sesion.activa()) return { name: 'ingresar' };
  if (destino.meta.roles && !destino.meta.roles.includes(sesion.usuario.rol))
    return { name: 'inicio' };
  return true;
});

export default router;
