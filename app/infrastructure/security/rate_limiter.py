import threading
import time
from collections import deque

from app.core.errors import DemasiadasSolicitudesError
from app.infrastructure.security.config import security_config


class LimitadorSolicitudes:
    """
    Limitador de ventana deslizante en memoria: permite como máximo `maximo`
    solicitudes por clave dentro de `ventana_segundos`.

    Limitación conocida: el estado vive en el proceso. Con varias réplicas de la API
    cada una lleva su propio contador; para un límite global habría que usar un
    almacén compartido (por ejemplo Redis).
    """

    _LIMITE_CLAVES_ANTES_DE_PURGAR = 10_000

    def __init__(self, maximo: int, ventana_segundos: int):
        self._maximo = maximo
        self._ventana = ventana_segundos
        self._eventos: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def intentar(self, clave: str) -> bool:
        """Registra la solicitud y devuelve False si la clave superó el límite."""
        ahora = time.monotonic()
        with self._lock:
            if len(self._eventos) > self._LIMITE_CLAVES_ANTES_DE_PURGAR:
                self._purgar(ahora)

            cola = self._eventos.setdefault(clave, deque())
            while cola and ahora - cola[0] >= self._ventana:
                cola.popleft()

            if len(cola) >= self._maximo:
                return False

            cola.append(ahora)
            return True

    def reiniciar(self) -> None:
        """Vacía todos los contadores (útil en pruebas)."""
        with self._lock:
            self._eventos.clear()

    def _purgar(self, ahora: float) -> None:
        for clave in list(self._eventos):
            cola = self._eventos[clave]
            while cola and ahora - cola[0] >= self._ventana:
                cola.popleft()
            if not cola:
                del self._eventos[clave]


limitador_recuperacion = LimitadorSolicitudes(
    maximo=security_config.RECUPERACION_MAX_SOLICITUDES,
    ventana_segundos=security_config.RECUPERACION_VENTANA_MINUTOS * 60,
)


def verificar_limite_recuperacion(email: str) -> None:
    """
    Limita las solicitudes de recuperación por correo. Cuenta todas las solicitudes,
    exista o no la cuenta, para que el límite no revele si el correo está registrado.
    """
    if not limitador_recuperacion.intentar(email.strip().lower()):
        raise DemasiadasSolicitudesError(
            "Se superó el límite de solicitudes de recuperación. Intente nuevamente más tarde."
        )
