# HealthSync

## Integrantes

- John David Gonzalez
- Cristian Alonso Cardona

## Descripción

HealthSync permite a pacientes y profesionales gestionar consultas escritas y compartir datos de salud con autorización del paciente. El proyecto utiliza Vue, Flask, MySQL, robots en C++, un servidor de correo de pruebas y un simulador de dispositivos.

## Ejecución

Con Docker y Compose en funcionamiento, ejecutar desde la carpeta del proyecto:

```bash
python3 scripts/configurar.py
docker compose up --build -d
docker compose ps -a
```

Si el equipo utiliza el ejecutable independiente, reemplazar `docker compose` por `docker-compose`. El configurador crea el archivo `.env` con claves nuevas y conserva uno existente. La configuración debe usar `CASO=healthsync`.

La aplicación se abre en el puerto local 8080 y el correo de pruebas en el 8025. Deben quedar funcionando web, backend, db, mailpit, mock-api, worker y monitor. El servicio `seed` termina después de preparar la base de datos y las cuentas de ejemplo, con código de salida 0.

## Cuentas de prueba

Las contraseñas se consultan en el `.env` generado en cada equipo. Los administradores usan `ADMIN_PASSWORD`; pacientes y profesionales usan `SEED_PASSWORD`. Ese archivo no se incluye en el paquete.

| Rol | Correo |
|---|---|
| Administrador | Valor de `ADMIN_EMAIL` en el `.env` |
| Administrador | `admin2@healthsync.test` |
| Paciente | `paciente1@healthsync.test` |
| Paciente | `paciente2@healthsync.test` |
| Profesional | `profesional1@healthsync.test` |
| Profesional | `profesional2@healthsync.test` |

En una instalación nueva, cada cuenta de ejemplo tiene 100 créditos. Pacientes y profesionales tienen además 100 puntos. La carga inicial no duplica estos saldos al repetirse. Los usuarios nuevos empiezan sin créditos y pueden recibirlos mediante una transferencia.

Para probar la aprobación de profesionales, registrar una cuenta nueva con una imagen ficticia de su tarjeta. Las métricas, alertas y consultas se preparan durante el recorrido de la aplicación.

## Funcionalidades

| Módulo | Estado | Funciones |
|---|---|---|
| Registro | Implementado | Cuentas por rol, documento profesional privado, aprobación manual o automática y avisos por correo. |
| Referidos y beneficios | Implementado | Código de referido, puntos y canje de acceso premium. |
| Datos de salud | Implementado | Vinculación de un dispositivo simulado e importación de cuatro tipos de métricas. |
| Consultas | Implementado; corrección de concurrencia pendiente | Publicación de horarios, reserva con cobro, chat, consentimiento, diagnóstico, notas e historial. |
| Alertas | Implementado | Reglas por umbral, detección de episodios y avisos al paciente o al profesional autorizado. |
| Créditos | Implementado | Transferencias entre cuentas e historial de movimientos. |

## Alcance y pendientes

La aplicación usa datos ficticios. No valida credenciales médicas reales ni realiza diagnósticos automáticos. La atención es escrita; no incluye videollamadas, cancelaciones, reembolsos, recargas ni pagos al profesional.

El permiso para consultar métricas se concede por consulta. La autorización para recibir alertas se configura por separado. Una consulta en curso no se cierra automáticamente al terminar su horario. Si una consulta confirmada no se inicia a tiempo, esta versión no ofrece recuperación.

Queda pendiente corregir los bloqueos concurrentes detectados al publicar y reservar franjas. Un fallo después de aceptar un correo puede provocar un envío repetido; revocar un permiso no retira un correo ya enviado.

La configuración está preparada para un entorno académico local con HTTP y una cuenta de base de datos root por defecto. No incluye recuperación de contraseña ni control persistente de intentos de acceso. El cierre de sesión elimina la cookie del navegador, pero no revoca una copia de esa cookie obtenida previamente.

## Documentación

El [README](README.md) contiene los requisitos, los comandos de inicio y un recorrido para probar los módulos.
