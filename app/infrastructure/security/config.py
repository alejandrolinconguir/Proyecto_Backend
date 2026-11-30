import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class SecurityConfig:
    JWT_SECRET: str = os.getenv(
        "JWT_SECRET",
        "super-secret-jwt-key-for-retrogames-backend-development-1234567890",
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTOS: int = int(os.getenv("ACCESS_TOKEN_MINUTOS", "15"))
    REFRESH_TOKEN_DIAS: int = int(os.getenv("REFRESH_TOKEN_DIAS", "7"))
    RECUPERACION_TOKEN_HORAS: int = int(os.getenv("RECUPERACION_TOKEN_HORAS", "2"))
    COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() in (
        "true",
        "1",
        "yes",
    )
    COOKIE_SAMESITE: str = os.getenv("COOKIE_SAMESITE", "lax")
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@retrogames.test")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "Admin1234!")


security_config = SecurityConfig()
