from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.refresh_token import RefreshToken
from app.domain.token_recuperacion import TokenRecuperacion
from app.infrastructure.mappers.refresh_token_mapper import (
    RefreshTokenMapper,
    TokenRecuperacionMapper,
)
from app.infrastructure.models import RefreshTokenORM, TokenRecuperacionORM


class RefreshTokenRepository:
    """
    Repositorio para persistencia de Refresh Tokens y Tokens de Recuperación.
    Soporta operaciones atómicas de rotación y revocación de familias completas.
    """

    def __init__(self, db: Session):
        self._db = db

    def crear(self, refresh_token: RefreshToken) -> RefreshToken:
        orm = RefreshTokenMapper.a_orm(refresh_token)
        self._db.add(orm)
        self._db.flush()
        return RefreshTokenMapper.a_dominio(orm)

    def obtener_por_hash(self, token_hash: str) -> Optional[RefreshToken]:
        stmt = select(RefreshTokenORM).where(RefreshTokenORM.token_hash == token_hash)
        orm = self._db.scalars(stmt).first()
        return RefreshTokenMapper.a_dominio(orm)

    def revocar_por_hash(self, token_hash: str, ahora: Optional[datetime] = None) -> None:
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        stmt = (
            update(RefreshTokenORM)
            .where(
                RefreshTokenORM.token_hash == token_hash,
                RefreshTokenORM.revocado_en.is_(None),
            )
            .values(revocado_en=ahora)
        )
        self._db.execute(stmt)
        self._db.flush()

    def revocar_familia(self, familia_id: str, ahora: Optional[datetime] = None) -> None:
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        stmt = (
            update(RefreshTokenORM)
            .where(
                RefreshTokenORM.familia_id == familia_id,
                RefreshTokenORM.revocado_en.is_(None),
            )
            .values(revocado_en=ahora)
        )
        self._db.execute(stmt)
        self._db.flush()

    def revocar_todos_de_usuario(self, usuario_id: int, ahora: Optional[datetime] = None) -> None:
        if ahora is None:
            ahora = datetime.now(timezone.utc)
        stmt = (
            update(RefreshTokenORM)
            .where(
                RefreshTokenORM.id_usuario == usuario_id,
                RefreshTokenORM.revocado_en.is_(None),
            )
            .values(revocado_en=ahora)
        )
        self._db.execute(stmt)
        self._db.flush()

    def rotar(
        self,
        token_anterior_hash: str,
        nuevo_token: RefreshToken,
        ahora: Optional[datetime] = None,
    ) -> RefreshToken:
        """
        Rotación en una sola operación/transacción:
        Revoca el token anterior e inserta el nuevo conservando la familia.
        """
        self.revocar_por_hash(token_anterior_hash, ahora)
        return self.crear(nuevo_token)

    # Métodos para TokenRecuperacion
    def crear_token_recuperacion(self, token_recuperacion: TokenRecuperacion) -> TokenRecuperacion:
        orm = TokenRecuperacionMapper.a_orm(token_recuperacion)
        self._db.add(orm)
        self._db.flush()
        return TokenRecuperacionMapper.a_dominio(orm)

    def obtener_token_recuperacion_por_hash(self, token_hash: str) -> Optional[TokenRecuperacion]:
        stmt = select(TokenRecuperacionORM).where(TokenRecuperacionORM.token_hash == token_hash)
        orm = self._db.scalars(stmt).first()
        return TokenRecuperacionMapper.a_dominio(orm)

    def marcar_token_recuperacion_usado(self, token_hash: str) -> None:
        stmt = update(TokenRecuperacionORM).where(TokenRecuperacionORM.token_hash == token_hash).values(usado=True)
        self._db.execute(stmt)
        self._db.flush()
