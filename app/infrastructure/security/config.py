import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _requerida(nombre: str, largo_minimo: int = 1) -> str:
    """Lee una variable de entorno obligatoria. Falla al arrancar si falta o es muy corta."""
    valor = os.getenv(nombre, "").strip()
    if len(valor) < largo_minimo:
        raise RuntimeError(
            f"Variable de entorno obligatoria '{nombre}' ausente o demasiado corta "
            f"(mínimo {largo_minimo} caracteres). Defínala en el archivo .env o en el entorno de despliegue."
        )
    return valor


def _booleano(nombre: str, defecto: str) -> bool:
    return os.getenv(nombre, defecto).lower() in ("true", "1", "yes")


@dataclass(frozen=True)
class SecurityConfig:
    # Sin valor por defecto: una clave de firma conocida invalidaría toda la seguridad JWT.
    JWT_SECRET: str = _requerida("JWT_SECRET", largo_minimo=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTOS: int = int(os.getenv("ACCESS_TOKEN_MINUTOS", "15"))
    REFRESH_TOKEN_DIAS: int = int(os.getenv("REFRESH_TOKEN_DIAS", "7"))
    RECUPERACION_TOKEN_HORAS: int = int(os.getenv("RECUPERACION_TOKEN_HORAS", "2"))
    # Límite de solicitudes de recuperación por correo dentro de una ventana de tiempo.
    RECUPERACION_MAX_SOLICITUDES: int = int(os.getenv("RECUPERACION_MAX_SOLICITUDES", "3"))
    RECUPERACION_VENTANA_MINUTOS: int = int(os.getenv("RECUPERACION_VENTANA_MINUTOS", "15"))
    # Solo para desarrollo/demostración: sustituye el envío de correo devolviendo el token en la respuesta.
    # En producción debe ser false (el token no debe viajar en la respuesta HTTP).
    RECUPERACION_EXPONER_TOKEN: bool = _booleano("RECUPERACION_EXPONER_TOKEN", "false")
    COOKIE_SECURE: bool = _booleano("COOKIE_SECURE", "false")
    COOKIE_SAMESITE: str = os.getenv("COOKIE_SAMESITE", "lax")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@retrogames.test")
    # Sin valor por defecto: la cuenta administradora no puede tener una clave pública.
    ADMIN_PASSWORD: str = _requerida("ADMIN_PASSWORD")


security_config = SecurityConfig()
