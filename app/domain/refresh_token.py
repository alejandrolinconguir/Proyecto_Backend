from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class RefreshToken:
    """
    Entidad de dominio RefreshToken.
    Representa una sesión con rotación y detección de reúso (familia_id).
    """

    usuario_id: int
    token_hash: str
    familia_id: str
    expira_en: datetime
    id: Optional[int] = None
    revocado_en: Optional[datetime] = None

    def esta_vigente(self, ahora: Optional[datetime] = None) -> bool:
        if self.revocado_en is not None:
            return False
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        expira = self.expira_en
        if expira.tzinfo is None and ahora.tzinfo is not None:
            expira = expira.replace(tzinfo=timezone.utc)
        elif expira.tzinfo is not None and ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=timezone.utc)
        return expira > ahora

    def revocar(self, ahora: Optional[datetime] = None) -> None:
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        self.revocado_en = ahora
