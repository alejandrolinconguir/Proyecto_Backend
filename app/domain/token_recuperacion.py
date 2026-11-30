from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass
class TokenRecuperacion:
    """
    Entidad de dominio para restablecimiento de contraseña de un solo uso.
    """

    usuario_id: int
    token_hash: str
    expira_en: datetime
    id: int | None = None
    usado: bool = False

    def esta_vigente(self, ahora: datetime | None = None) -> bool:
        if self.usado:
            return False
        if ahora is None:
            ahora = datetime.now(UTC)
        expira = self.expira_en
        if expira.tzinfo is None and ahora.tzinfo is not None:
            expira = expira.replace(tzinfo=UTC)
        elif expira.tzinfo is not None and ahora.tzinfo is None:
            ahora = ahora.replace(tzinfo=UTC)
        return expira > ahora

    def marcar_usado(self) -> None:
        self.usado = True
