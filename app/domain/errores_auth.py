"""
Excepciones de dominio para el módulo de autenticación y autorización.
"""
from app.core.errors import (
    AppError,
    NoAutenticadoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    CuentaInactivaError,
    PermisoDenegadoError,
    TokenInvalidoError,
    TokenExpiradoError,
    CorreoYaRegistradoError,
    TokenRecuperacionInvalidoError,
)

__all__ = [
    "AppError",
    "NoAutenticadoError",
    "CredencialesInvalidasError",
    "CuentaBloqueadaError",
    "CuentaInactivaError",
    "PermisoDenegadoError",
    "TokenInvalidoError",
    "TokenExpiradoError",
    "CorreoYaRegistradoError",
    "TokenRecuperacionInvalidoError",
]
