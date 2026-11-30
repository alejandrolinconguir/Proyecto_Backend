from typing import Optional

from app.domain.usuario import Usuario
from app.infrastructure.models import UsuarioORM


class UsuarioMapper:
    @staticmethod
    def a_dominio(orm: Optional[UsuarioORM]) -> Optional[Usuario]:
        if orm is None:
            return None
        return Usuario(
            id_usuario=orm.id_usuario,
            email=orm.email,
            password_hash=orm.password_hash,
            activo=orm.activo,
            es_admin=orm.es_admin,
            token_version=orm.token_version,
            intentos_fallidos=orm.intentos_fallidos,
            bloqueado_hasta=orm.bloqueado_hasta,
        )

    @staticmethod
    def a_orm(dominio: Usuario) -> UsuarioORM:
        return UsuarioORM(
            id_usuario=dominio.id_usuario,
            email=dominio.email,
            password_hash=dominio.password_hash,
            activo=dominio.activo,
            es_admin=dominio.es_admin,
            token_version=dominio.token_version,
            intentos_fallidos=dominio.intentos_fallidos,
            bloqueado_hasta=dominio.bloqueado_hasta,
        )

    @staticmethod
    def actualizar_orm(orm: UsuarioORM, dominio: Usuario) -> None:
        orm.email = dominio.email
        orm.password_hash = dominio.password_hash
        orm.activo = dominio.activo
        orm.es_admin = dominio.es_admin
        orm.token_version = dominio.token_version
        orm.intentos_fallidos = dominio.intentos_fallidos
        orm.bloqueado_hasta = dominio.bloqueado_hasta
