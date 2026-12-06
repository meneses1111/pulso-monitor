# Arquitectura y decisiones

```mermaid
flowchart LR
    V[Panel Vue] -->|JSON| A[API FastAPI]
    A -->|Consultas| P[(PostgreSQL)]
    R[Comprobación periódica] -->|GET con límite de tiempo| S[Servicios propios]
    R -->|Muestra y transición| P
```

FastAPI abre el pool de PostgreSQL, aplica las migraciones y arranca un ciclo de comprobación durante el ciclo de vida de la aplicación. La versión local usa un solo proceso. Los destinos se leen de la configuración del operador. El cliente HTTP aplica un tiempo máximo a cada comprobación, conserva el estado HTTP y clasifica los fallos. Sigue registrando los tiempos incluso si un servicio devuelve un error.

La disponibilidad se calcula como el porcentaje de comprobaciones exitosas de las últimas 24 horas. El p95 es el percentil 95 de la latencia de las respuestas exitosas de esa misma ventana. Estas métricas miden las comprobaciones observadas. Si Pulso se detiene, el intervalo sin comprobaciones no cuenta como tiempo de caída de un servicio.

## Modelo de datos

| Tabla | Responsabilidad |
| --- | --- |
| `service` | Catálogo, último resultado y contador de fallos consecutivos. |
| `http_check` | Historial de tiempo, éxito, código de respuesta y clase de error. |
| `incident` | Fecha de detección y de recuperación. Un índice parcial garantiza un único incidente abierto por servicio. |
| `schema_migration` | Versiones SQL aplicadas durante el arranque. |

Cada muestra bloquea la fila del servicio durante la transacción. El estado, la muestra y el incidente se actualizan en la misma transacción. El monitor ignora muestras anteriores al último registro. Al alcanzar el umbral de fallos se abre un incidente. La primera comprobación satisfactoria restablece el estado y cierra la misma fila.

Se guardan fechas con `TIMESTAMPTZ`. La interfaz presenta las horas en `America/Bogota`. El historial de cada servicio está indexado por fecha y la API limita el volumen que entrega al panel.

La configuración de la base se suministra por entorno. El servidor local escucha en loopback, las rutas del panel son de consulta y los destinos se gestionan desde un archivo del operador. El modo de demostración agrega un control dedicado para su propio servicio.
