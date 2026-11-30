import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

import jwt

from app.core.errors import TokenExpiradoError, TokenInvalidoError
from app.infrastructure.security.config import security_config


class JwtService:
    """
    Servicio de generación y verificación de JWT (JSON Web Tokens).
    Utiliza algoritmo simétrico HS256 con validación estricta de claims.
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
        ahora = datetime.now(timezone.utc)
        expiracion = ahora + timedelta(minutes=duracion_minutos)

        payload = {
            "sub": str(usuario_id),
            "email": email,
            "es_admin": es_admin,
            "ver": token_version,
            "iat": int(ahora.timestamp()),
            "exp": int(expiracion.timestamp()),
            "jti": str(uuid.uuid4()),
        }

        token = jwt.encode(payload, self._secret, algorithm=self._algorithm)
        return token

    def decodificar_token(self, token: str) -> Dict[str, Any]:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["sub", "exp", "iat", "ver", "es_admin"]},
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise TokenExpiradoError("El token de acceso ha expirado")
        except jwt.InvalidTokenError as exc:
            raise TokenInvalidoError(f"Token no válido: {str(exc)}")


jwt_service = JwtService()
