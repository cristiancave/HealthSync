<script setup>
import { computed, nextTick, onMounted, ref } from 'vue';
import { api } from '@/api';
import HealthIcon from '@/components/HealthIcon.vue';
const paso = ref(1);
const cargando = ref(true);
const enviando = ref(false);
const roles = ref({});
const formulario = ref({
  nombre: '',
  nacimiento: '',
  email: '',
  password: '',
  rol: 'paciente',
  codigo_referido: '',
});
const documento = ref(null);
const mensaje = ref('');
const error = ref('');
const errores = ref({});
const titulo = ref(null);
const hoy = new Date();
const fechaMaxima = `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}-${String(hoy.getDate()).padStart(2, '0')}`;
const rolesPublicos = computed(() =>
  Object.entries(roles.value).filter(([, datos]) => datos.registro_publico),
);
async function cargar() {
  cargando.value = true;
  error.value = '';
  try {
    roles.value = (await api('/config')).roles;
  } catch (e) {
    error.value = e.message;
  } finally {
    cargando.value = false;
  }
}
onMounted(cargar);
async function enfocarPrimerError() {
  await nextTick();
  document.getElementById(Object.keys(errores.value)[0])?.focus();
}
function validarPerfil() {
  const datos = formulario.value;
  if (!roles.value[datos.rol]?.registro_publico)
    errores.value.rol = 'Elige un tipo de cuenta disponible.';
  if (
    datos.nombre.trim().length < 2 ||
    datos.nombre.trim().length > 120 ||
    /[\x00-\x1f]/.test(datos.nombre)
  )
    errores.value.nombre = 'Escribe un nombre de 2 a 120 caracteres.';
  if (
    !/^\d{4}-\d{2}-\d{2}$/.test(datos.nacimiento) ||
    datos.nacimiento < '1900-01-01' ||
    datos.nacimiento > fechaMaxima
  )
    errores.value.nacimiento = 'Elige una fecha válida entre 1900 y hoy.';
}
function validarAcceso() {
  const datos = formulario.value;
  if (datos.email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(datos.email.trim()))
    errores.value.email = 'Escribe un correo electrónico válido.';
  if (datos.password.length < 10 || datos.password.length > 128)
    errores.value.password = 'Usa entre 10 y 128 caracteres.';
  if (datos.rol === 'profesional') {
    if (!documento.value) errores.value.documento = 'Adjunta tu tarjeta profesional ficticia.';
    else if (
      !['image/png', 'image/jpeg'].includes(documento.value.type) ||
      documento.value.size > 5 * 1024 * 1024
    )
      errores.value.documento = 'Selecciona un PNG o JPEG de máximo 5 MB.';
  }
}
async function continuar() {
  errores.value = {};
  error.value = '';
  validarPerfil();
  if (Object.keys(errores.value).length) return enfocarPrimerError();
  paso.value = 2;
  await nextTick();
  titulo.value?.focus();
}
async function volver() {
  paso.value = 1;
  error.value = '';
  errores.value = {};
  await nextTick();
  titulo.value?.focus();
}
async function registrar() {
  if (enviando.value) return;
  errores.value = {};
  error.value = '';
  validarPerfil();
  validarAcceso();
  if (Object.keys(errores.value).length) {
    if (errores.value.nombre || errores.value.nacimiento || errores.value.rol) paso.value = 1;
    return enfocarPrimerError();
  }
  enviando.value = true;
  try {
    const cuerpo = new FormData();
    Object.entries(formulario.value).forEach(([clave, valor]) => cuerpo.append(clave, valor));
    if (formulario.value.rol === 'profesional' && documento.value)
      cuerpo.append('documento', documento.value);
    mensaje.value = (await api('/auth/registro', { metodo: 'POST', cuerpo })).mensaje;
    formulario.value.password = '';
    await nextTick();
    titulo.value?.focus();
  } catch (e) {
    enviando.value = false;
    error.value = e.message;
    const texto = e.message.toLowerCase();
    const campo = /referido|código/.test(texto)
      ? 'codigo-referido'
      : texto.includes('correo')
        ? 'email'
        : texto.includes('contraseña')
          ? 'password'
          : texto.includes('nacimiento')
            ? 'nacimiento'
            : texto.includes('nombre')
              ? 'nombre'
              : /documento|tarjeta|imagen/.test(texto)
                ? 'documento'
                : null;
    if (campo) {
      errores.value[campo] = e.message;
      if (['nombre', 'nacimiento'].includes(campo)) paso.value = 1;
      await enfocarPrimerError();
    }
  } finally {
    enviando.value = false;
  }
}
</script>
<template>
  <div class="hs-auth-layout"
    ><aside class="hs-story"
      ><p class="hs-eyebrow">Un espacio para cuidarte</p><h1>Tu bienestar.<br />Más cerca.</h1
      ><p>Crea tu perfil y da el primer paso en HealthSync.</p
      ><div class="hs-promise"
        ><span class="hs-icon"><HealthIcon name="lock" /></span
        ><div
          ><strong>Tus documentos, privados</strong
          ><p>Disponibles solo para ti y administración.</p></div
        ></div
      ><div class="hs-promise"
        ><span class="hs-icon hs-icon-lavender"><HealthIcon name="document" /></span
        ><div
          ><strong>Una solicitud clara</strong
          ><p>Usamos datos y tarjetas ficticias en este entorno académico.</p></div
        ></div
      ></aside
    >
    <section
      class="hs-card"
      aria-labelledby="registro-titulo"
      :aria-busy="cargando || enviando"
    >
      <template v-if="mensaje"
        ><span :class="['hs-badge', formulario.rol === 'profesional' ? 'hs-badge-pending' : '']">{{
          formulario.rol === 'profesional' ? 'Solicitud pendiente' : 'Cuenta activa'
        }}</span
        ><h2
          ref="titulo"
          id="registro-titulo"
          tabindex="-1"
          class="hs-section-gap"
          >{{
            formulario.rol === 'profesional' ? 'Recibimos tu solicitud' : 'Tu espacio está listo'
          }}</h2
        ><p
          role="status"
          class="hs-notice hs-notice-success"
          >{{ mensaje }}</p
        ><p
          v-if="formulario.rol === 'profesional'"
          class="hs-muted hs-small"
          >Podrás ingresar después de la aprobación. El robot comprueba la completitud técnica de
          los datos y del documento ficticio; no valida credenciales médicas reales.</p
        ><RouterLink
          v-else
          class="hs-btn"
          to="/ingresar"
          >Ingresar a mi cuenta<HealthIcon name="arrow" /></RouterLink
        ><RouterLink
          v-if="formulario.rol === 'profesional'"
          class="hs-btn hs-btn-secondary"
          to="/"
          >Volver al inicio</RouterLink
        ></template
      >
      <template v-else
        ><ol
          class="hs-stepper"
          aria-label="Progreso del registro"
          ><li :aria-current="paso === 1 ? 'step' : undefined">1 · Tu perfil</li
          ><li :aria-current="paso === 2 ? 'step' : undefined">2 · Tu acceso</li></ol
        ><h2
          ref="titulo"
          id="registro-titulo"
          tabindex="-1"
          >{{ paso === 1 ? 'Crea tu espacio de salud' : 'Protege tu acceso' }}</h2
        ><p class="hs-muted hs-small">{{
          paso === 1
            ? 'Primero, cuéntanos cómo vas a usar HealthSync.'
            : 'Tu correo y una contraseña para tu cuenta.'
        }}</p>
        <p
          v-if="cargando"
          role="status"
          class="hs-loading"
          >Preparando el registro…</p
        ><template v-else-if="!rolesPublicos.length"
          ><p
            role="alert"
            class="hs-notice hs-notice-error"
            >{{ error || 'No pudimos preparar el registro.' }}</p
          ><button
            class="hs-btn hs-btn-secondary"
            @click="cargar"
            >Volver a intentar</button
          ></template
        >
        <form
          v-else
          novalidate
          @submit.prevent="paso === 1 ? continuar() : registrar()"
        >
          <fieldset
            :disabled="enviando"
            style="border: 0; padding: 0; margin: 0; min-width: 0"
          >
            <div v-show="paso === 1"
              ><div
                id="rol"
                class="hs-role-options"
                role="group"
                aria-label="Tipo de cuenta"
                tabindex="-1"
                :aria-describedby="errores.rol ? 'error-rol' : undefined"
                ><button
                  v-for="[clave, datos] in rolesPublicos"
                  :key="clave"
                  type="button"
                  class="hs-role-option"
                  :aria-pressed="formulario.rol === clave"
                  @click="formulario.rol = clave"
                  ><HealthIcon :name="clave === 'paciente' ? 'user' : 'heart'" /><strong>{{
                    clave === 'paciente' ? 'Soy paciente' : 'Soy profesional'
                  }}</strong
                  ><span>{{
                    clave === 'paciente' ? 'Quiero cuidar mi salud' : 'Quiero brindar atención'
                  }}</span></button
                ></div
              ><p
                v-if="errores.rol"
                id="error-rol"
                class="hs-field-error"
                >{{ errores.rol }}</p
              ><label
                class="hs-field"
                for="nombre"
                >Nombre completo<input
                  id="nombre"
                  v-model="formulario.nombre"
                  required
                  minlength="2"
                  maxlength="120"
                  class="hs-input"
                  autocomplete="name"
                  placeholder="Tu nombre"
                  :aria-invalid="!!errores.nombre"
                  :aria-describedby="errores.nombre ? 'error-nombre' : undefined"
                /><span
                  v-if="errores.nombre"
                  id="error-nombre"
                  class="hs-field-error"
                  >{{ errores.nombre }}</span
                ></label
              ><label
                class="hs-field"
                for="nacimiento"
                >Fecha de nacimiento<input
                  id="nacimiento"
                  v-model="formulario.nacimiento"
                  required
                  type="date"
                  min="1900-01-01"
                  :max="fechaMaxima"
                  class="hs-input"
                  autocomplete="bday"
                  :aria-invalid="!!errores.nacimiento"
                  :aria-describedby="errores.nacimiento ? 'error-nacimiento' : undefined"
                /><span
                  v-if="errores.nacimiento"
                  id="error-nacimiento"
                  class="hs-field-error"
                  >{{ errores.nacimiento }}</span
                ></label
              ></div
            >
            <div v-show="paso === 2"
              ><label
                class="hs-field"
                for="email"
                >Correo electrónico<input
                  id="email"
                  v-model="formulario.email"
                  required
                  type="email"
                  maxlength="254"
                  class="hs-input"
                  autocomplete="email"
                  placeholder="nombre@ejemplo.test"
                  :aria-invalid="!!errores.email"
                  :aria-describedby="errores.email ? 'error-email' : undefined"
                /><span
                  v-if="errores.email"
                  id="error-email"
                  class="hs-field-error"
                  >{{ errores.email }}</span
                ></label
              ><label
                class="hs-field"
                for="password"
                >Contraseña<input
                  id="password"
                  v-model="formulario.password"
                  required
                  minlength="10"
                  maxlength="128"
                  type="password"
                  class="hs-input"
                  autocomplete="new-password"
                  :aria-invalid="!!errores.password"
                  :aria-describedby="errores.password ? 'error-password' : 'password-ayuda'"
                /><span
                  id="password-ayuda"
                  class="hs-help"
                  >Usa entre 10 y 128 caracteres.</span
                ><span
                  v-if="errores.password"
                  id="error-password"
                  class="hs-field-error"
                  >{{ errores.password }}</span
                ></label
              >
              <label
                class="hs-field"
                for="codigo-referido"
                >Código de referido <span class="hs-help">Opcional</span
                ><input
                  id="codigo-referido"
                  v-model="formulario.codigo_referido"
                  maxlength="64"
                  class="hs-input"
                  autocapitalize="characters"
                  autocomplete="off"
                  :aria-invalid="!!errores['codigo-referido']"
                  :aria-describedby="errores['codigo-referido'] ? 'error-referido' : undefined"
                /><span
                  v-if="errores['codigo-referido']"
                  id="error-referido"
                  class="hs-field-error"
                  >{{ errores['codigo-referido'] }}</span
                ></label
              >
              <div
                v-show="formulario.rol === 'profesional'"
                class="hs-upload"
                ><label
                  class="hs-field"
                  for="documento"
                  >Tarjeta profesional ficticia<input
                    id="documento"
                    type="file"
                    :required="formulario.rol === 'profesional'"
                    accept="image/png,image/jpeg"
                    class="hs-input"
                    :aria-invalid="!!errores.documento"
                    :aria-describedby="
                      errores.documento ? 'documento-ayuda error-documento' : 'documento-ayuda'
                    "
                    @change="documento = $event.target.files[0] || null"
                  /><span
                    v-if="errores.documento"
                    id="error-documento"
                    class="hs-field-error"
                    >{{ errores.documento }}</span
                  ></label
                ><p
                  id="documento-ayuda"
                  class="hs-help"
                  >PNG o JPEG · máximo 5 MB y 16 megapíxeles. Tu cuenta quedará pendiente. Solo se
                  comprueba la completitud técnica; usa datos ficticios.</p
                ></div
              >
            </div>
            <p
              v-if="error"
              role="alert"
              class="hs-notice hs-notice-error"
              >{{ error }}</p
            ><p
              v-else-if="Object.keys(errores).length"
              role="alert"
              class="hs-field-error"
              >Revisa los campos indicados antes de continuar.</p
            >
            <div class="hs-form-actions"
              ><button
                v-if="paso === 2"
                type="button"
                class="hs-btn hs-btn-link"
                @click="volver"
                >Volver</button
              ><button
                class="hs-btn"
                :disabled="enviando"
                ><span
                  v-if="enviando"
                  class="hs-spinner"
                  aria-hidden="true"
                ></span
                >{{ enviando ? 'Creando tu cuenta…' : paso === 1 ? 'Continuar' : 'Crear mi cuenta'
                }}<HealthIcon
                  v-if="!enviando"
                  name="arrow" /></button
            ></div>
          </fieldset> </form
        ><p class="hs-private"><HealthIcon name="lock" />Tus documentos se mantienen privados.</p
        ><p class="hs-small hs-muted hs-section-gap"
          >¿Ya tienes una cuenta? <RouterLink to="/ingresar">Ingresar</RouterLink></p
        >
      </template>
    </section></div
  >
</template>
