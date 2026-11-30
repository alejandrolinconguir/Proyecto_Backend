from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.domain.usuario import Usuario
from app.routers.dependencies import get_admin_actual, get_usuario_service
from app.schemas.auth import UsuarioResponseDTO
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/usuarios", tags=["Gestión de Usuarios (Admin)"])


@router.get(
    "",
    response_model=list[UsuarioResponseDTO],
    summary="Listar usuarios registrados (Solo Administradores)",
)
def listar_usuarios(
    activo: Optional[bool] = Query(None, description="Filtrar por estado activo/inactivo"),
    _: Usuario = Depends(get_admin_actual),
    usuario_service: UsuarioService = Depends(get_usuario_service),
):
    return usuario_service.listar(activo=activo)


@router.post(
    "/{id_usuario}/activar",
    response_model=UsuarioResponseDTO,
    summary="Activar o desbloquear cuenta de usuario (Solo Administradores)",
)
def activar_usuario(
    id_usuario: int,
    _: Usuario = Depends(get_admin_actual),
    usuario_service: UsuarioService = Depends(get_usuario_service),
):
    return usuario_service.activar(id_usuario)


@router.post(
    "/{id_usuario}/desactivar",
    response_model=UsuarioResponseDTO,
    summary="Desactivar cuenta de usuario (Solo Administradores)",
)
def desactivar_usuario(
    id_usuario: int,
    admin_actual: Usuario = Depends(get_admin_actual),
    usuario_service: UsuarioService = Depends(get_usuario_service),
):
    return usuario_service.desactivar(
        id_usuario=id_usuario,
        admin_solicitante_id=admin_actual.id_usuario,
    )
