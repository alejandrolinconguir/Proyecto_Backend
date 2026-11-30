import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.errors import TokenExpiradoError, TokenInvalidoError
from app.infrastructure.security.config import security_config

# Propósito exclusivo de cada tipo de token (claim "type").
TIPO_ACCESS = "access"
TIPO_RECUPERACION = "recuperacion"

_CLAIMS_REQUERIDOS = {
    TIPO_ACCESS: ["sub", "exp", "iat", "jti", "type", "ver", "es_admin"],
    TIPO_RECUPERACION: ["sub", "exp", "iat", "jti", "type"],
}


class JwtService:
    """
    Servicio de generación y verificación de JWT (JSON Web Tokens).
    Utiliza algoritmo simétrico HS256 con validación estricta de claims
    (firma, algoritmo, sub, exp, iat, jti y propósito del token).
    """

    def __init__(
        self,
        secret: str = security_config.JWT_SECRET,
        algorithm: str = security_config.JWT_ALGORITHM,
    ):
        self._secret = secret
        self._algorithm = algorithm

    def emitir_access_token(
        self,
        usuario_id: int,
        email: str,
        es_admin: bool,
        token_version: int,
        duracion_minutos: int = security_config.ACCESS_TOKEN_MINUTOS,
    ) -> str:
        ahora = datetime.now(UTC)
        expiracion = ahora + timedelta(minutes=duracion_minutos)

        payload = {
            "sub": str(usuario_id),
            "type": TIPO_ACCESS,
            "email": email,
            "es_admin": es_admin,
            "ver": token_version,
            "iat": int(ahora.timestamp()),
            "exp": int(expiracion.timestamp()),
            "jti": str(uuid.uuid4()),
        }

        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def emitir_token_recuperacion(
        self,
        usuario_id: int,
        duracion_horas: int = security_config.RECUPERACION_TOKEN_HORAS,
    ) -> tuple[str, str, datetime]:
        """
        Emite un JWT firmado de un solo propósito (restablecer contraseña).
        Retorna (token, jti, fecha_expiracion). El jti se persiste (hasheado) para
        poder marcar el token como usado y garantizar que solo sirva una vez.
        """
        ahora = datetime.now(UTC)
        expiracion = ahora + timedelta(hours=duracion_horas)
        jti = str(uuid.uuid4())

        payload = {
            "sub": str(usuario_id),
            "type": TIPO_RECUPERACION,
            "iat": int(ahora.timestamp()),
            "exp": int(expiracion.timestamp()),
            "jti": jti,
        }

        token = jwt.encode(payload, self._secret, algorithm=self._algorithm)
        return token, jti, expiracion

    def decodificar_token(self, token: str, tipo_esperado: str = TIPO_ACCESS) -> dict[str, Any]:
        """
        Valida firma, algoritmo, vigencia y claims obligatorios, y exige que el
        propósito (claim "type") coincida con el esperado.
        """
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": _CLAIMS_REQUERIDOS[tipo_esperado]},
            )
        except jwt.ExpiredSignatureError:
            raise TokenExpiradoError("El token ha expirado")
        except jwt.InvalidTokenError as exc:
            raise TokenInvalidoError(f"Token no válido: {exc!s}")

        if payload.get("type") != tipo_esperado:
            raise TokenInvalidoError("Token no válido: el token no corresponde a este propósito")
        return payload


jwt_service = JwtService()
