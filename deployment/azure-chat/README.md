# Asistente en Azure

Este directorio conserva el empaquetado del asistente desplegado. No ejecuta ni modifica los extractores. El servidor de entrada está en `azure_chat_server.py`; los módulos de consulta en `etl/`; la función de enlace en `api/chat/`.

Requiere un Container Apps Environment con almacenamiento `model-cache` montado en `/content/models`, runtime Python en `runtime.tar.gz` y pesos Ollama persistentes. `make_release.py` genera un ZIP y una plantilla ARM desde los datos actuales del repositorio. Revisar los nombres de recursos y región antes de recrear en otra cuenta. La plantilla mantiene una réplica (4 CPU, 8 GiB): genera consumo mientras exista. No ejecutarla para solamente publicar código en GitHub.

Configuración: `CHAT_RELEASE` identifica la versión; `CHAT_PAYLOAD` indica la ruta privada del ZIP en Blob; `CHAT_PAYLOAD_SHA256` verifica su integridad. La identidad administrada necesita lectura del contenedor de artefactos. El parámetro ARM `bridgeToken` es secreto y se configura fuera de Git. En Static Web Apps establecer `TACNA_CHAT_URL` y `TACNA_CHAT_TOKEN` como configuración del servidor; nunca incluirlos en JavaScript. Publicar `docs/` y `api/` mediante Static Web Apps CLI, incluyendo las exportaciones públicas de `data/` bajo `docs/data/` solo en el paquete de despliegue.

En Azure la web consulta `/data/` y `/api/chat`. GitHub Pages conserva su origen de datos de GitHub y no activa el asistente de Azure automáticamente. Los archivos de datos, PDF, pesos, ZIP y secretos no forman parte de este cambio. El proceso GPU por lotes es independiente y no se modifica aquí.

Las estadísticas, especialidades, años y navegación de tesis se calculan directamente sobre el catálogo. Qwen se usa para consultas de contenido; sus pesos no fueron entrenados. El clasificador ligero de elecciones y su evaluación están en `evaluation/CONVERSATION_TRAINING_REPORT.md`. Los límites de espera no garantizan diez segundos en toda situación de red o arranque.
