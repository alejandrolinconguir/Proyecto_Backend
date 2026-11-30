from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional


@dataclass
class TokenRecuperacion:
    """
    Entidad de dominio para restablecimiento de contraseña de un solo uso.
    """

    usuario_id: int
    token_hash: str
    expira_en: datetime
    id: Optional[int] = None
    usado: bool = False

    def esta_vigente(self, ahora: Optional[datetime] = None) -> bool:
        if self.usado:
            return False
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        expira = self.expira_en
        if expira.tzinfo is None and ahora.tzinfo is not None:
            expira = expira.replace(tzinfo=timezone.utc)
        elif expira.tzinfo is not None and ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=timezone.utc)
        return expira > ahora

    def marcar_usado(self) -> None:
        self.usado = True
