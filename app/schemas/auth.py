import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegistroDTO(BaseModel):
    """Datos necesarios para registrar un nuevo usuario."""

    email: str = Field(
        ...,
        max_length=254,
        description="Correo electrónico institucional o personal",
        examples=["jugador@retrogames.test"],
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="Contraseña segura (mínimo 8 caracteres)",
        examples=["SuperClaveSegura123!"],
    )

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor: str) -> str:
        valor_limpio = valor.strip().lower()
        if not PATRON_CORREO.match(valor_limpio):
            raise ValueError("El correo electrónico no tiene un formato válido")
        return valor_limpio

    @field_validator("password")
    @classmethod
    def validar_password(cls, valor: str) -> str:
        if len(valor.strip()) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        return valor


class LoginDTO(BaseModel):
    """Credenciales para iniciar sesión."""

    email: str = Field(..., description="Correo electrónico", examples=["admin@retrogames.test"])
    password: str = Field(..., description="Contraseña", examples=["Admin1234!"])

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor: str) -> str:
        return valor.strip().lower()


class TokenResponseDTO(BaseModel):
    """Respuesta con token de acceso JWT (el refresh token viaja en cookie HTTP-Only)."""

    access_token: str
    token_type: str = "bearer"


class UsuarioResponseDTO(BaseModel):
    """Representación pública de un usuario."""

    id: Optional[int] = Field(None, alias="id_usuario")
    id_usuario: Optional[int] = None
    email: str
    activo: bool
    es_admin: bool

    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    def __init__(self, **data):
        super().__init__(**data)
        if self.id_usuario is None and self.id is not None:
            self.id_usuario = self.id
        elif self.id is None and self.id_usuario is not None:
            self.id = self.id_usuario


class SolicitarRecuperacionDTO(BaseModel):
    """Solicitud de recuperación de contraseña."""

    email: str = Field(..., description="Correo asociado a la cuenta")

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor: str) -> str:
        return valor.strip().lower()


class RestablecerPasswordDTO(BaseModel):
    """Restablecimiento de contraseña mediante token uniuso."""

    token: str = Field(..., min_length=10, description="Token de recuperación recibido")
    nueva_password: str = Field(..., min_length=8, max_length=128, description="Nueva contraseña segura")

    @field_validator("nueva_password")
    @classmethod
    def validar_password(cls, valor: str) -> str:
        if len(valor.strip()) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        return valor


class MensajeResponseDTO(BaseModel):
    """Respuesta genérica informativa."""

    mensaje: str
    detalles: Optional[dict] = None
