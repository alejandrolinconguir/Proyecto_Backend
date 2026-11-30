from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional


@dataclass
class Usuario:
    """
    Entidad de dominio Usuario (alineada a la arquitectura limpia y pautas del curso).
    Representa una cuenta de usuario con credenciales, roles y estado de seguridad.
    """

    email: str
    password_hash: str
    id_usuario: Optional[int] = None
    activo: bool = True
    es_admin: bool = False
    token_version: int = 1
    intentos_fallidos: int = 0
    bloqueado_hasta: Optional[datetime] = None

    @property
    def id(self) -> Optional[int]:
        return self.id_usuario

    @id.setter
    def id(self, value: Optional[int]) -> None:
        self.id_usuario = value

    def __post_init__(self):
        if not self.email or "@" not in self.email:
            raise ValueError("El correo electrónico no es válido")
        self.email = self.email.strip().lower()

    def esta_bloqueado(self, ahora: Optional[datetime] = None) -> bool:
        if self.bloqueado_hasta is None:
            return False
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        # Normalizar tz si uno es naive y el otro aware
        bloqueado = self.bloqueado_hasta
        if bloqueado.tzinfo is None and ahora.tzinfo is not None:
            bloqueado = bloqueado.replace(tzinfo=timezone.utc)
        elif bloqueado.tzinfo is not None and ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=timezone.utc)
        return bloqueado > ahora

    def registrar_fallo(
        self,
        ahora: Optional[datetime] = None,
        max_intentos: int = 5,
        minutos_bloqueo: int = 15,
    ) -> None:
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        self.intentos_fallidos += 1
        if self.intentos_fallidos >= max_intentos:
            self.bloqueado_hasta = ahora + timedelta(minutes=minutos_bloqueo)

    def registrar_exito(self) -> None:
        self.intentos_fallidos = 0
        self.bloqueado_hasta = None

    def invalidar_sesiones(self) -> None:
        """Incrementa token_version para invalidar todos los access tokens emitidos previamente."""
        self.token_version += 1

    def activar(self) -> None:
        self.activo = True

    def desactivar(self) -> None:
        self.activo = False
