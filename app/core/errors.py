from typing import Any


class AppError(Exception):
    status_code: int = 400
    code: str = "ERROR_GENERICO"

    def __init__(self, message: str, details: list[Any] | None = None):
        self.message = message
        self.details = details or []
        super().__init__(message)


# Errores genéricos reutilizables
class NoEncontradoError(AppError):
    status_code = 404
    code = "RECURSO_NO_ENCONTRADO"


class ConflictoError(AppError):
    status_code = 409
    code = "CONFLICTO"


class SolicitudInvalidaError(AppError):
    status_code = 400
    code = "SOLICITUD_INVALIDA"


# Errores de videojuegos
class VideojuegoNoEncontradoError(NoEncontradoError):
    code = "VIDEOJUEGO_NO_ENCONTRADO"


class CategoriaNoEncontradaError(NoEncontradoError):
    code = "CATEGORIA_NO_ENCONTRADA"


# Errores de categorías
class CategoriaYaExisteError(ConflictoError):
    code = "CATEGORIA_YA_EXISTE"


class ParametroInvalidoError(SolicitudInvalidaError):
    code = "PARAMETRO_INVALIDO"


# Errores de clientes
class ClienteNoEncontradoError(NoEncontradoError):
    code = "CLIENTE_NO_ENCONTRADO"

    def __init__(self, id_cliente: int):
        super().__init__(f"No existe un cliente con el ID solicitado ({id_cliente})")


class ClienteCorreoDuplicadoError(ConflictoError):
    code = "CLIENTE_CORREO_DUPLICADO"

    def __init__(self, correo: str):
        super().__init__(f"Ya existe un cliente registrado con el correo '{correo}'")


# Errores de arriendos
class ArriendoNoEncontradoError(NoEncontradoError):
    code = "ARRIENDO_NO_ENCONTRADO"


class VideojuegoNoDisponibleError(ConflictoError):
    code = "VIDEOJUEGO_NO_DISPONIBLE"


class ClienteTieneArriendoActivoError(ConflictoError):
    code = "CLIENTE_TIENE_ARRIENDO_ACTIVO"


class FechaDevolucionInvalidaError(SolicitudInvalidaError):
    code = "FECHA_DEVOLUCION_INVALIDA"


class VideojuegoNoEncontradoEnArriendoError(NoEncontradoError):
    code = "VIDEOJUEGO_NO_ENCONTRADO"


# Errores de Autenticación y Autorización
class NoAutenticadoError(AppError):
    status_code = 401
    code = "NO_AUTENTICADO"


class CredencialesInvalidasError(NoAutenticadoError):
    code = "CREDENCIALES_INVALIDAS"

    def __init__(self, message: str = "Credenciales incorrectas"):
        super().__init__(message)


class CuentaBloqueadaError(AppError):
    status_code = 429
    code = "CUENTA_BLOQUEADA"

    def __init__(
        self,
        message: str = "Cuenta bloqueada temporalmente por múltiples intentos fallidos",
    ):
        super().__init__(message)


class CuentaInactivaError(AppError):
    status_code = 403
    code = "CUENTA_INACTIVA"

    def __init__(self, message: str = "La cuenta está inactiva o deshabilitada"):
        super().__init__(message)


class PermisoDenegadoError(AppError):
    status_code = 403
    code = "PERMISO_DENEGADO"

    def __init__(self, message: str = "No posee permisos suficientes para realizar esta acción"):
        super().__init__(message)


class TokenInvalidoError(NoAutenticadoError):
    code = "TOKEN_INVALIDO"

    def __init__(self, message: str = "Token de autenticación inválido o expirado"):
        super().__init__(message)


class TokenExpiradoError(TokenInvalidoError):
    code = "TOKEN_EXPIRADO"

    def __init__(self, message: str = "El token de autenticación ha expirado"):
        super().__init__(message)


class CorreoYaRegistradoError(ConflictoError):
    code = "CORREO_YA_REGISTRADO"

    def __init__(self, correo: str):
        super().__init__(f"Ya existe una cuenta registrada con el correo '{correo}'")


class TokenRecuperacionInvalidoError(SolicitudInvalidaError):
    code = "TOKEN_RECUPERACION_INVALIDO"

    def __init__(self, message: str = "El token de recuperación no es válido o ya ha expirado"):
        super().__init__(message)


class DemasiadasSolicitudesError(AppError):
    status_code = 429
    code = "DEMASIADAS_SOLICITUDES"

    def __init__(self, message: str = "Demasiadas solicitudes. Intente nuevamente más tarde."):
        super().__init__(message)
