"""
Excepciones de dominio para el módulo de autenticación y autorización.
"""

from app.core.errors import (
    AppError,
    CorreoYaRegistradoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    CuentaInactivaError,
    NoAutenticadoError,
    PermisoDenegadoError,
    TokenExpiradoError,
    TokenInvalidoError,
    TokenRecuperacionInvalidoError,
)

__all__ = [
    "AppError",
    "CorreoYaRegistradoError",
    "CredencialesInvalidasError",
    "CuentaBloqueadaError",
    "CuentaInactivaError",
    "NoAutenticadoError",
    "PermisoDenegadoError",
    "TokenExpiradoError",
    "TokenInvalidoError",
    "TokenRecuperacionInvalidoError",
]
