from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher


class PasswordHasher:
    """
    Servicio de hashing de contraseñas con Argon2id.
    Incluye mitigación contra ataques de temporización (timing attacks)
    mediante el uso de un hash ficticio precomputado.
    """

    def __init__(self):
        # Utiliza los parámetros recomendados para Argon2id según pauta del curso
        self._hasher = PasswordHash((Argon2Hasher(),))
        # Hash ficticio precomputado para consumir el mismo tiempo de CPU
        # cuando un usuario no existe en la base de datos (defensa timing attacks)
        self._hash_ficticio = self._hasher.hash("dummy_timing_mitigation_password_uct")

    def hashear(self, password: str) -> str:
        return self._hasher.hash(password)

    def verificar(self, password: str, hash_almacenado: str) -> bool:
        return self._hasher.verify(password, hash_almacenado)

    def consumir_tiempo_ficticio(self, password: str) -> bool:
        """
        Ejecuta una verificación real contra un hash ficticio.
        Siempre retorna False pero consume el tiempo computacional esperado.
        """
        self._hasher.verify(password, self._hash_ficticio)
        return False


password_hasher = PasswordHasher()
