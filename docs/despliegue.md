# Desplegar Pulso y Turnos en un servidor

## Render · demostración

El [Blueprint de Render](../render.yaml) crea dos servicios y una base PostgreSQL dedicada con el plan gratuito. Los datos de Turnos se guardan en el esquema `turnos` y los de Pulso en `public`. La base acepta conexiones por la red interna de Render. El entorno público de Turnos permite consultar salas y disponibilidad, y la [demo de concurrencia](https://meneses1111.github.io/turnos-api/) muestra una reserva ejecutada en el entorno de prueba.

Abre [Desplegar en Render](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2Fmeneses1111%2Fpulso-monitor) para revisar los recursos del Blueprint. Comprueba después el catálogo de Turnos y el panel de Pulso. El plan gratuito suspende los servicios inactivos y su base PostgreSQL caduca a los 30 días. [Límites del plan gratuito](https://render.com/docs/free)

## Servidor propio

Usa bases de datos de demostración separadas. Las dos aplicaciones aplican sus migraciones al iniciar. Un entorno nuevo de Turnos incluye dos salas ficticias. El historial comienza cuando Pulso se conecta a su base y comprueba el servicio.

## Turnos API

El [repositorio de Turnos API](https://github.com/meneses1111/turnos-api#demo-con-postgresql) incluye su Dockerfile. El contenedor escucha en el puerto 8080. Configura `TURNOS_DB_URL` en formato JDBC PostgreSQL, `TURNOS_DB_USER` y `TURNOS_DB_PASSWORD` en el servicio de alojamiento. El catálogo de salas responde en `/api/v1/resources`.

## Pulso Monitor

Compila desde el directorio raíz con `docker build -t pulso-monitor .`. Configura `PULSO_DSN` en formato de conexión PostgreSQL y monta un archivo de destinos del operador en `/app/config/targets.json`, con `PULSO_CONFIG=/app/config/targets.json`. El contenedor escucha en 8091, configurable con `UVICORN_PORT`. Usa `/api/health` para comprobar la conexión a la base.

En el archivo de destinos usa la dirección de Turnos accesible desde el contenedor de Pulso, incluida la ruta `/api/v1/resources`. Puedes partir de [targets.example.json](../config/targets.example.json) y usar un intervalo de 60 segundos para la demo alojada.

En un servidor público, coloca los servicios tras un proxy HTTPS. Limita el acceso a los endpoints de reserva si compartes una única base y deja `PULSO_DEMO` sin definir para deshabilitar el control de simulación. Verifica que ambos servicios puedan ejecutarse continuamente si necesitas registrar caídas durante las horas sin visitas al panel.
