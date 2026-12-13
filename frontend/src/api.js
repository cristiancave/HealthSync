export class ErrorApi extends Error {
  constructor(mensaje, estado) {
    super(mensaje);
    this.estado = estado;
  }
}

let tokenCsrf = null;

export async function api(ruta, { metodo = 'GET', cuerpo } = {}) {
  metodo = metodo.toUpperCase();
  const opciones = {
    method: metodo,
    credentials: 'include',
    headers: { Accept: 'application/json' },
  };
  if (!['GET', 'HEAD'].includes(metodo)) {
    if (!tokenCsrf) tokenCsrf = (await api('/auth/csrf')).csrf_token;
    opciones.headers['X-CSRF-Token'] = tokenCsrf;
    if (cuerpo instanceof FormData) opciones.body = cuerpo;
    else {
      opciones.headers['Content-Type'] = 'application/json';
      opciones.body = JSON.stringify(cuerpo ?? {});
    }
  }
  const respuesta = await fetch(`/api${ruta}`, opciones);
  const datos = await respuesta.json().catch(() => ({}));
  if (datos.csrf_token) tokenCsrf = datos.csrf_token;
  if (!respuesta.ok) {
    if (respuesta.status === 403) tokenCsrf = null;
    throw new ErrorApi(datos.error || `Error ${respuesta.status}`, respuesta.status);
  }
  if (ruta === '/auth/salir') tokenCsrf = null;
  return datos;
}
