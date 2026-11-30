import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Política única de contraseña: misma regla en registro y en restablecimiento.
LARGO_MINIMO_PASSWORD = 12
LARGO_MAXIMO_PASSWORD = 128


def _validar_largo_password(valor: str) -> str:
    if len(valor.strip()) < LARGO_MINIMO_PASSWORD:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MINIMO_PASSWORD} caracteres")
    return valor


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
        min_length=LARGO_MINIMO_PASSWORD,
        max_length=LARGO_MAXIMO_PASSWORD,
        description=f"Contraseña segura (mínimo {LARGO_MINIMO_PASSWORD} caracteres)",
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
        return _validar_largo_password(valor)


class LoginDTO(BaseModel):
    """Credenciales para iniciar sesión."""

    email: str = Field(..., description="Correo electrónico", examples=["jugador@retrogames.test"])
    password: str = Field(..., description="Contraseña", examples=["SuperClaveSegura123!"])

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

    id: int | None = Field(None, alias="id_usuario")
    id_usuario: int | None = None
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
    """Restablecimiento de contraseña mediante el JWT de recuperación (un solo uso)."""

    token: str = Field(..., min_length=10, description="Token de recuperación recibido")
    nueva_password: str = Field(
        ...,
        min_length=LARGO_MINIMO_PASSWORD,
        max_length=LARGO_MAXIMO_PASSWORD,
        description=f"Nueva contraseña segura (mínimo {LARGO_MINIMO_PASSWORD} caracteres)",
    )

    @field_validator("nueva_password")
    @classmethod
    def validar_password(cls, valor: str) -> str:
        return _validar_largo_password(valor)


class MensajeResponseDTO(BaseModel):
    """Respuesta genérica informativa."""

    mensaje: str
    detalles: dict | None = None
