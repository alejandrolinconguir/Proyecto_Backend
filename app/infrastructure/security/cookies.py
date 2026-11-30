from fastapi import Response

from app.infrastructure.security.config import security_config


def poner_cookie_refresh(
    response: Response,
    refresh_token: str,
    dias: int = security_config.REFRESH_TOKEN_DIAS,
    secure: bool = security_config.COOKIE_SECURE,
    samesite: str = security_config.COOKIE_SAMESITE,
) -> None:
    """
    Configura la cookie HTTP-Only segura para el Refresh Token.
    Se limita el Path exclusivamente a '/auth' para no exponer la cookie a otros endpoints.
    """
    max_age = dias * 24 * 60 * 60
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        max_age=max_age,
        expires=max_age,
        path="/auth",
        httponly=True,
        secure=secure,
        samesite=samesite,
    )


def borrar_cookie_refresh(
    response: Response,
    secure: bool = security_config.COOKIE_SECURE,
    samesite: str = security_config.COOKIE_SAMESITE,
) -> None:
    """Elimina la cookie de Refresh Token."""
    response.delete_cookie(
        key="refresh_token",
        path="/auth",
        httponly=True,
        secure=secure,
        samesite=samesite,
    )
