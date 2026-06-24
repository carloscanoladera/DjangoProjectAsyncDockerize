import os
from django.core.asgi import get_asgi_application
# Importamos el enrutador de protocolos de Channels
from channels.routing import ProtocolTypeRouter

# Configura los ajustes de tu proyecto (mantenemos tu nombre actual)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DjangoProjectAsync.settings')

# 1. Inicializa la aplicación ASGI base de Django para peticiones HTTP tradicionales
django_asgi_app = get_asgi_application()

# 2. Definimos el enrutador principal del servidor asíncrono
application = ProtocolTypeRouter({
    # Cuando entre una petición web HTTP/HTTPS normal, la maneja Django de forma asíncrona
    "http": django_asgi_app,

    # Nota: Si más adelante añades WebSockets (ws://) a tu proyecto de posts,
    # simplemente agregarás la clave "websocket" en este mismo diccionario.
})
