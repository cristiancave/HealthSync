# HealthSync

Aplicación de salud digital desarrollada por John David Gonzalez y Cristian Alonso Cardona. Permite registrar pacientes y profesionales, importar métricas de dispositivos simulados, gestionar consultas, configurar alertas y transferir créditos.

La interfaz utiliza el sistema visual Menta. El servidor está construido con Flask, la base de datos es MySQL y los procesos periódicos están escritos en C++.

## Requisitos

- Docker con Compose.
- Python 3 para generar la configuración.
- Puertos locales 8080, 8025 y 3306 disponibles.

## Inicio

Desde la carpeta del proyecto:

```bash
python3 scripts/configurar.py
docker compose up --build -d
docker compose ps -a
```

Si el equipo utiliza el ejecutable independiente, sustituir `docker compose` por `docker-compose`. La primera construcción requiere conexión para descargar imágenes y dependencias.

El configurador crea `.env` con claves nuevas y conserva uno existente. La variable `CASO` debe tener el valor `healthsync`. No compartir ese archivo ni cambiar las credenciales de una base que ya tenga datos.

La aplicación se abre en el puerto local 8080 y el correo de pruebas en el 8025. Las cuentas y las variables que contienen sus contraseñas están descritas en [ENTREGA.md](ENTREGA.md).

## Servicios

| Servicio | Función |
|---|---|
| web | Interfaz Vue y servidor nginx. |
| backend | API Flask, permisos y operaciones de negocio. |
| db | Base de datos MySQL. |
| seed | Migraciones y cuentas de ejemplo. Termina con código 0. |
| worker | Aprobación de profesionales y envío de avisos cada minuto. |
| monitor | Evaluación de alertas cada segundo. |
| mailpit | Captura los correos de prueba; no los envía a Internet. |
| mock-api | Simula la API de dispositivos. |

Después del arranque deben quedar siete servicios funcionando y `seed` terminado. Si el inicio falla, revisar:

```bash
docker compose logs seed backend
```

Para detener los contenedores conservando los datos:

```bash
docker compose down
```

Las migraciones se aplican sin borrar los volúmenes. La base y los documentos profesionales se almacenan en volúmenes separados.

## Recorrido de prueba

1. Ingresar como paciente, revisar los créditos y vincular un dispositivo para importar sus métricas.
2. Ingresar como profesional en otro perfil del navegador y publicar una franja futura.
3. Reservar la franja desde el paciente con saldo suficiente. En el horario reservado, iniciar la atención como profesional.
4. Probar el chat, otorgar o revocar permiso para consultar métricas y cerrar la consulta con diagnóstico y notas ficticias.
5. Configurar una alerta y revisar sus correos en Mailpit. Probar una transferencia entre cuentas activas.
6. Registrar un profesional con una imagen ficticia para probar su aprobación desde administración o mediante el robot.

Las pestañas de un mismo perfil comparten sesión. Usar perfiles separados o cerrar sesión al cambiar de rol. Consultar las limitaciones conocidas en [ENTREGA.md](ENTREGA.md).

## Generar el paquete

```bash
python3 scripts/empaquetar.py --grupo HealthSync --solo-entrega
```

El comando genera un ZIP y su SHA-256 en `entregas`. El nombre se usa para la carpeta del paquete; no es un identificador de grupo. La copia contiene el código, las migraciones, la configuración de ejemplo, estas instrucciones y la ficha. Excluye credenciales, datos privados, dependencias instaladas y documentación adicional.
