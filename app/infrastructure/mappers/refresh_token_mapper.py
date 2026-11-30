from typing import Optional

from app.domain.refresh_token import RefreshToken
from app.domain.token_recuperacion import TokenRecuperacion
from app.infrastructure.models import RefreshTokenORM, TokenRecuperacionORM


class RefreshTokenMapper:
    @staticmethod
    def a_dominio(orm: Optional[RefreshTokenORM]) -> Optional[RefreshToken]:
        if orm is None:
            return None
        return RefreshToken(
            id=orm.id,
            usuario_id=orm.id_usuario,
            token_hash=orm.token_hash,
            familia_id=orm.familia_id,
            expira_en=orm.expira_en,
            revocado_en=orm.revocado_en,
        )

    @staticmethod
    def a_orm(dominio: RefreshToken) -> RefreshTokenORM:
        return RefreshTokenORM(
            id=dominio.id,
            id_usuario=dominio.usuario_id,
            token_hash=dominio.token_hash,
            familia_id=dominio.familia_id,
            expira_en=dominio.expira_en,
            revocado_en=dominio.revocado_en,
        )


class TokenRecuperacionMapper:
    @staticmethod
    def a_dominio(orm: Optional[TokenRecuperacionORM]) -> Optional[TokenRecuperacion]:
        if orm is None:
            return None
        return TokenRecuperacion(
            id=orm.id,
            usuario_id=orm.id_usuario,
            token_hash=orm.token_hash,
            expira_en=orm.expira_en,
            usado=orm.usado,
        )

    @staticmethod
    def a_orm(dominio: TokenRecuperacion) -> TokenRecuperacionORM:
        return TokenRecuperacionORM(
            id=dominio.id,
            id_usuario=dominio.usuario_id,
            token_hash=dominio.token_hash,
            expira_en=dominio.expira_en,
            usado=dominio.usado,
        )
