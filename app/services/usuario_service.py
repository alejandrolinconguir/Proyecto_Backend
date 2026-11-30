from typing import Optional

from sqlalchemy.orm import Session

from app.core.errors import NoEncontradoError, PermisoDenegadoError
from app.domain.usuario import Usuario
from app.repositories.usuario_repository import UsuarioRepository


class UsuarioService:
    """
    Servicio de gestión administrativa de usuarios (aprobación, activación, desactivación).
    """

    def __init__(self, db: Session):
        self._db = db
        self._repo = UsuarioRepository(db)

    def listar(self, activo: Optional[bool] = None) -> list[Usuario]:
        return self._repo.listar(activo=activo)

    def obtener_por_id(self, id_usuario: int) -> Usuario:
        usuario = self._repo.obtener_por_id(id_usuario)
        if usuario is None:
            raise NoEncontradoError(f"No existe usuario con ID {id_usuario}")
        return usuario

    def activar(self, id_usuario: int) -> Usuario:
        usuario = self.obtener_por_id(id_usuario)
        usuario.activar()
        usuario.registrar_exito()
        actualizado = self._repo.actualizar(usuario)
        self._db.commit()
        return actualizado

    def desactivar(self, id_usuario: int, admin_solicitante_id: int) -> Usuario:
        if id_usuario == admin_solicitante_id:
            raise PermisoDenegadoError("No puedes desactivar tu propia cuenta de administrador")
        usuario = self.obtener_por_id(id_usuario)
        usuario.desactivar()
        usuario.invalidar_sesiones()
        actualizado = self._repo.actualizar(usuario)
        self._db.commit()
        return actualizado
