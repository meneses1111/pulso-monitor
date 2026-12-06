# Requisitos de la primera versión

El usuario de Pulso mantiene aplicaciones propias y necesita saber si responden, cuánto tardan y cuándo se recuperan tras una interrupción.

| Requisito | Criterio de aceptación |
| --- | --- |
| Comprobaciones periódicas | El monitor consulta las URL configuradas con un límite de tiempo y guarda el código HTTP, la duración y el resultado. |
| Detección de incidentes | Al alcanzar el umbral consecutivo de fallos se abre un incidente. Las comprobaciones fallidas adicionales conservan ese incidente. Una respuesta satisfactoria lo cierra. |
| Disponibilidad y latencia | El panel muestra el último estado conocido, la proporción de comprobaciones satisfactorias y el p95 de latencia de las respuestas correctas de las últimas 24 horas. |
| Historial por servicio | El usuario puede seleccionar un servicio, consultar sus comprobaciones recientes y ver sus interrupciones. |
| Demostración reproducible | En modo demo se puede alternar una respuesta HTTP entre éxito y fallo y observar ambos cambios en el historial. |
| Instalación reproducible | El proyecto documenta la configuración local, aplica las migraciones al iniciar y verifica backend y frontend con GitHub Actions. |

La primera versión usa un catálogo de URL definido localmente por el operador y un proceso de monitoreo. El panel se ejecuta en la misma máquina que el monitor.
