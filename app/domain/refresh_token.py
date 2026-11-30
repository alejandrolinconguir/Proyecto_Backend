from dataclasses import dataclass
from datetime import UTC, datetime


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
    id: int | None = None
    revocado_en: datetime | None = None

    def esta_vigente(self, ahora: datetime | None = None) -> bool:
        if self.revocado_en is not None:
            return False
        if ahora is None:
            ahora = datetime.now(UTC)
        expira = self.expira_en
        if expira.tzinfo is None and ahora.tzinfo is not None:
            expira = expira.replace(tzinfo=UTC)
        elif expira.tzinfo is not None and ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=UTC)
        return expira > ahora

    def revocar(self, ahora: datetime | None = None) -> None:
        if ahora is None:
            ahora = datetime.now(UTC)
        self.revocado_en = ahora
