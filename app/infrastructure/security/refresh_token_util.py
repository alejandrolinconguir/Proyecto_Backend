import hashlib
import secrets


def generar_token_opaco() -> str:
    """Genera un token aleatorio criptográficamente seguro (URL-safe)."""
    return secrets.token_urlsafe(32)


def hashear_token_opaco(token: str) -> str:
    """Calcula el hash SHA-256 de un token para almacenamiento seguro en BD."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
