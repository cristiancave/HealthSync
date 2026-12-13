<script setup>
import HealthIcon from '@/components/HealthIcon.vue';
import { sesion } from '@/sesion';
</script>
<template>
  <section class="hs-hero">
    <div
      ><p class="hs-eyebrow">Un espacio para cuidarte</p><h1>Tu bienestar.<br />Más cerca.</h1
      ><p class="hs-muted"
        >Un lugar para dar el primer paso: crea tu perfil y conoce a los profesionales activos de
        HealthSync.</p
      ><div class="hs-actions"
        ><RouterLink
          class="hs-btn"
          :to="sesion.usuario ? '/panel' : '/registro'"
          >{{ sesion.usuario ? 'Ir a mi espacio' : 'Crear mi cuenta'
          }}<HealthIcon name="arrow" /></RouterLink
        ><RouterLink
          class="hs-btn hs-btn-secondary"
          to="/directorio"
          >Conocer profesionales</RouterLink
        ></div
      ></div
    >
    <aside
      class="hs-hero-panel"
      aria-label="Cómo comenzar"
      ><div class="hs-promise"
        ><span class="hs-icon"><HealthIcon name="user" /></span
        ><div
          ><strong>Un perfil para ti</strong><p>Regístrate como paciente o profesional.</p></div
        ></div
      ><div class="hs-promise"
        ><span class="hs-icon hs-icon-lavender"><HealthIcon name="document" /></span
        ><div
          ><strong>Documentos privados</strong
          ><p
            >Las tarjetas ficticias solo están disponibles para su titular y administración.</p
          ></div
        ></div
      ><div class="hs-promise"
        ><span class="hs-icon hs-icon-blue"><HealthIcon name="search" /></span
        ><div
          ><strong>Profesionales en un lugar</strong
          ><p>Consulta los perfiles activos en el directorio.</p></div
        ></div
      ></aside
    >
  </section>
  <section class="hs-card"
    ><p class="hs-eyebrow">Tu salud, conectada</p><h2>De tus métricas a la consulta</h2
    ><p class="hs-muted"
      >Como paciente, importa métricas de tu dispositivo simulado, agenda consultas escritas y
      configura alertas. Los profesionales publican horarios y atienden sus consultas. También
      puedes transferir créditos ficticios y participar en referidos.</p
    ><p class="hs-small hs-muted"
      >Este es un proyecto académico. La aprobación de una cuenta comprueba que la solicitud esté
      completa; no acredita credenciales médicas reales.</p
    ></section
  >
</template>
