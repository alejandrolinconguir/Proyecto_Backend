from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.usuario import Usuario
from app.infrastructure.mappers.usuario_mapper import UsuarioMapper
from app.infrastructure.models import UsuarioORM


class UsuarioRepository:
    """
    Repositorio para persistencia y consultas de la entidad Usuario.
    """

    def __init__(self, db: Session):
        self._db = db

    def obtener_por_email(self, email: str) -> Optional[Usuario]:
        email_limpio = email.strip().lower()
        stmt = select(UsuarioORM).where(func.lower(UsuarioORM.email) == email_limpio)
        orm = self._db.scalars(stmt).first()
        return UsuarioMapper.a_dominio(orm)

    def obtener_por_id(self, id_usuario: int) -> Optional[Usuario]:
        orm = self._db.get(UsuarioORM, id_usuario)
        return UsuarioMapper.a_dominio(orm)

    def crear(self, usuario: Usuario) -> Usuario:
        orm = UsuarioMapper.a_orm(usuario)
        self._db.add(orm)
        self._db.flush()
        return UsuarioMapper.a_dominio(orm)

    def actualizar(self, usuario: Usuario) -> Usuario:
        orm = self._db.get(UsuarioORM, usuario.id_usuario)
        if orm:
            UsuarioMapper.actualizar_orm(orm, usuario)
            self._db.flush()
            return UsuarioMapper.a_dominio(orm)
        return usuario

    def listar(self, activo: Optional[bool] = None) -> list[Usuario]:
        stmt = select(UsuarioORM)
        if activo is not None:
            stmt = stmt.where(UsuarioORM.activo == activo)
        orm_list = self._db.scalars(stmt.order_by(UsuarioORM.id_usuario)).all()
        return [UsuarioMapper.a_dominio(u) for u in orm_list]
