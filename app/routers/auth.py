import logging

from fastapi import APIRouter, Cookie, Depends, Response, status

from app.domain.usuario import Usuario
from app.infrastructure.security.config import security_config
from app.infrastructure.security.cookies import (
    borrar_cookie_refresh,
    poner_cookie_refresh,
)
from app.infrastructure.security.rate_limiter import verificar_limite_recuperacion
from app.routers.dependencies import get_auth_service, get_usuario_actual
from app.schemas.auth import (
    LoginDTO,
    MensajeResponseDTO,
    RegistroDTO,
    RestablecerPasswordDTO,
    SolicitarRecuperacionDTO,
    TokenResponseDTO,
    UsuarioResponseDTO,
)
from app.schemas.error import respuestas_error
from app.services.auth_service import AuthService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.post(
    "/registro",
    response_model=UsuarioResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar una nueva cuenta de usuario",
)
def registrar(
    datos: RegistroDTO,
    auth_service: AuthService = Depends(get_auth_service),
):
    usuario = auth_service.registrar(
        email=datos.email,
        password=datos.password,
        es_admin=False,
    )
    return usuario


@router.post(
    "/login",
    response_model=TokenResponseDTO,
    summary="Iniciar sesión y obtener tokens de acceso",
)
def login(
    datos: LoginDTO,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    access_token, refresh_token, _ = auth_service.iniciar_sesion(
        email=datos.email,
        password=datos.password,
    )
    # Configura la cookie HttpOnly segura limitada a /auth
    poner_cookie_refresh(response, refresh_token)

    return TokenResponseDTO(access_token=access_token, token_type="bearer")


@router.post(
    "/refresh",
    response_model=TokenResponseDTO,
    summary="Renovar access token mediante rotación de refresh token",
)
def refresh(
    response: Response,
    refresh_token: str | None = Cookie(None),
    auth_service: AuthService = Depends(get_auth_service),
):
    access_token, nuevo_refresh_token, _ = auth_service.renovar(refresh_token)
    poner_cookie_refresh(response, nuevo_refresh_token)

    return TokenResponseDTO(access_token=access_token, token_type="bearer")


@router.post(
    "/logout",
    response_model=MensajeResponseDTO,
    summary="Cerrar la sesión actual",
)
def logout(
    response: Response,
    refresh_token: str | None = Cookie(None),
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.cerrar_sesion(refresh_token)
    borrar_cookie_refresh(response)
    return MensajeResponseDTO(mensaje="Sesión cerrada exitosamente")


@router.post(
    "/logout-todos",
    response_model=MensajeResponseDTO,
    summary="Cerrar todas las sesiones activas del usuario",
)
def logout_todos(
    response: Response,
    usuario_actual: Usuario = Depends(get_usuario_actual),
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.cerrar_todas_las_sesiones(usuario_actual.id_usuario)
    borrar_cookie_refresh(response)
    return MensajeResponseDTO(mensaje="Todas las sesiones han sido cerradas")


@router.get(
    "/me",
    response_model=UsuarioResponseDTO,
    summary="Consultar datos del usuario autenticado",
)
def consultar_me(
    usuario_actual: Usuario = Depends(get_usuario_actual),
):
    return usuario_actual


@router.post(
    "/recuperar-password",
    response_model=MensajeResponseDTO,
    summary="Solicitar token para restablecer contraseña",
    responses=respuestas_error(422, 429),
)
def recuperar_password(
    datos: SolicitarRecuperacionDTO,
    auth_service: AuthService = Depends(get_auth_service),
):
    # El límite cuenta toda solicitud (exista o no la cuenta) para no revelar si el correo está registrado.
    verificar_limite_recuperacion(datos.email)

    token = auth_service.solicitar_recuperacion(datos.email)

    detalles = None
    if security_config.RECUPERACION_EXPONER_TOKEN:
        # Solo desarrollo/demostración (sustituye al correo). Si la cuenta no existe se devuelve un
        # token ficticio inutilizable, así la respuesta es indistinguible de la de una cuenta real.
        detalles = {"token_recuperacion_dev": token or auth_service.emitir_token_recuperacion_ficticio()}
    elif token:
        # Simulación de envío de correo: el token queda en el log del servidor, nunca en la respuesta HTTP.
        logger.warning("[SIMULACION DE CORREO] Token de recuperación para %s: %s", datos.email, token)

    return MensajeResponseDTO(
        mensaje="Si el correo ingresado se encuentra registrado, se han generado las instrucciones de recuperación.",
        detalles=detalles,
    )


@router.post(
    "/restablecer-password",
    response_model=MensajeResponseDTO,
    summary="Restablecer contraseña mediante JWT de recuperación de un solo uso",
    responses=respuestas_error(400, 422),
)
def restablecer_password(
    datos: RestablecerPasswordDTO,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
):
    auth_service.restablecer_password(
        token=datos.token,
        nueva_password=datos.nueva_password,
    )
    borrar_cookie_refresh(response)
    return MensajeResponseDTO(mensaje="Contraseña actualizada exitosamente. Inicie sesión nuevamente.")
