# Pulso Monitor

Monitor de disponibilidad de servicios propios. Pulso realiza comprobaciones HTTP periódicas, conserva el historial y registra caídas y recuperaciones en un panel web.

**Python 3.13 · FastAPI · Vue 3 · PostgreSQL 18**

[Requisitos](docs/requisitos.md) · [Arquitectura y modelo de datos](docs/arquitectura.md) · [Historial de versiones](CHANGELOG.md)

## Demostración

El panel muestra el estado de los servicios, el porcentaje de comprobaciones satisfactorias y el p95 de latencia de las respuestas exitosas de las últimas 24 horas. Selecciona un servicio para consultar su gráfica y sus últimas comprobaciones.

En modo demo, pulsa **Simular caída**. El servicio de demostración responderá `503` y aparecerá un incidente tras dos fallos consecutivos. Pulsa **Restaurar servicio** y Pulso cerrará el mismo incidente cuando vuelva a obtener un `200`. Los valores que aparecen en el panel vienen de las comprobaciones ejecutadas.

### Monitorear Turnos API

La prueba de integración usa una instancia de [Turnos API](https://github.com/meneses1111/turnos-api) con PostgreSQL y datos ficticios. Pulso consultó su catálogo HTTP, pasó a **Fuera de línea** después de dos fallos consecutivos al detener la API y cerró ese mismo incidente al recibir un `200` tras reiniciarla.

![Pulso muestra Turnos API en línea y el incidente como recuperado](docs/demo/turnos-recuperado.png)

Para repetir el recorrido, inicia Turnos en el puerto 8088, inicia Pulso con su configuración incluida y espera hasta que Turnos figure en línea. Desde Turnos, ejecuta `docker compose stop turnos`. Cuando Pulso muestre un incidente activo, ejecuta `docker compose start turnos` y comprueba que el incidente aparezca como recuperado.

## Instalación local

Necesitas Python 3.13, uv, Node.js 24 y PostgreSQL 18. Crea un rol para Pulso y una base vacía de aplicación. La base de pruebas es independiente. Ejecuta los comandos con la cuenta administradora de PostgreSQL y las herramientas `createuser` y `createdb` en `PATH`.

```powershell
createuser -U postgres --pwprompt pulso
createdb -U postgres -O pulso pulso
createdb -U postgres -O pulso pulso_test
```

Desde la raíz del repositorio, instala las dependencias bloqueadas y construye el panel.

```powershell
uv sync --locked
npm ci --prefix frontend
npm run build --prefix frontend
```

Inicia el servidor local en PowerShell 7. Pulso aplica las migraciones SQL durante el arranque.

```powershell
$encodedPassword = [Uri]::EscapeDataString((Read-Host 'Contraseña del rol pulso' -MaskInput))
$env:PULSO_DSN = "postgresql://pulso:${encodedPassword}@127.0.0.1:5432/pulso"
$env:PULSO_DEMO = '1'
uv run --locked python backend/serve.py
```

Abre `http://127.0.0.1:8091/` para ver el panel o `/docs` para explorar la API. En Linux o macOS ejecuta los mismos comandos de instalación y exporta las variables equivalentes.

La configuración incluida toma como referencia Turnos API en `http://127.0.0.1:8088/api/v1/resources`. Puedes crear `config/targets.json` a partir de [targets.example.json](config/targets.example.json) y definir `PULSO_CONFIG=config/targets.json` para vigilar tus propios servicios. `PULSO_DEMO` es optativo y se activa con `1`. El control de demostración queda disponible únicamente en ese modo.

| Ruta | Información |
| --- | --- |
| `GET /api/health` | Comprueba que la API consulta PostgreSQL. |
| `GET /api/dashboard` | Resumen, estado de servicios e incidentes. |
| `GET /api/services/{id}/checks?limit=60` | Comprobaciones recientes de un servicio. |

## Verificación

Consulta la [guía de despliegue en contenedores](docs/despliegue.md) para conectar Pulso a un PostgreSQL propio y a una instancia de Turnos.

Define `PULSO_TEST_DSN` con la conexión de `pulso_test`. Ruff valida estilo, pytest verifica lógica y persistencia con PostgreSQL, y Playwright comprueba la demo en un navegador real.

```powershell
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pytest
npm run build --prefix frontend
Set-Location frontend
npx playwright install chromium
npm run test:e2e
```

Si el panel de demostración ya ocupa el puerto 8091, define `PULSO_TEST_PORT=8092` para iniciar una instancia de pruebas aparte.

El flujo de [GitHub Actions](.github/workflows/ci.yml) reproduce estas comprobaciones en Linux. Las ramas de trabajo se integran en `main` mediante un commit de merge y las versiones se marcan con etiquetas Git anotadas.
