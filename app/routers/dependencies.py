from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import (
    CuentaInactivaError,
    NoAutenticadoError,
    PermisoDenegadoError,
    TokenInvalidoError,
)
from app.domain.usuario import Usuario
from app.infrastructure.database import get_db
from app.infrastructure.security.jwt_service import jwt_service
from app.repositories.usuario_repository import UsuarioRepository
from app.services.auth_service import AuthService
from app.services.usuario_service import UsuarioService

# El login recibe JSON (no un formulario OAuth2), por lo que Swagger solo debe pedir el token ya emitido.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Pegue el access_token obtenido en POST /auth/login (sin la palabra Bearer).",
)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def get_usuario_service(db: Session = Depends(get_db)) -> UsuarioService:
    return UsuarioService(db)


def get_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    """
    Dependencia de seguridad que extrae, valida y verifica el access token JWT.
    Valida vigencia, integridad de firma y la versión de sesión (token_version).
    """
    token = credenciales.credentials if credenciales else None
    if not token:
        raise NoAutenticadoError("Se requiere cabecera de autorización Bearer")

    payload = jwt_service.decodificar_token(token)

    sub = payload.get("sub")
    if not sub:
        raise TokenInvalidoError("Token inválido: falta identificador de usuario")

    try:
        usuario_id = int(sub)
    except ValueError:
        raise TokenInvalidoError("Identificador de usuario corrupto en el token")

    token_ver = payload.get("ver")

    usuario_repo = UsuarioRepository(db)
    usuario = usuario_repo.obtener_por_id(usuario_id)

    if usuario is None:
        raise NoAutenticadoError("El usuario asociado al token no existe")

    if not usuario.activo:
        raise CuentaInactivaError("La cuenta del usuario está inactiva")

    # Si token_ver no coincide con el token_version del usuario,
    # significa que las sesiones fueron invalidadas globalmente
    if token_ver is not None and token_ver != usuario.token_version:
        raise TokenInvalidoError("El token corresponde a una sesión invalidada previamente")

    return usuario


def get_admin_actual(
    usuario_actual: Usuario = Depends(get_usuario_actual),
) -> Usuario:
    """
    Dependencia que restringe el acceso exclusivamente a usuarios administradores.
    """
    if not usuario_actual.es_admin:
        raise PermisoDenegadoError("Acceso restringido: requiere permisos de administrador")
    return usuario_actual
