import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.errors import (
    CorreoYaRegistradoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    CuentaInactivaError,
    NoAutenticadoError,
    TokenExpiradoError,
    TokenInvalidoError,
    TokenRecuperacionInvalidoError,
)
from app.domain.refresh_token import RefreshToken
from app.domain.token_recuperacion import TokenRecuperacion
from app.domain.usuario import Usuario
from app.infrastructure.security.config import security_config
from app.infrastructure.security.jwt_service import TIPO_RECUPERACION, jwt_service
from app.infrastructure.security.password_hasher import password_hasher
from app.infrastructure.security.refresh_token_util import (
    generar_token_opaco,
    hashear_token_opaco,
)
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.usuario_repository import UsuarioRepository


class AuthService:
    """
    Servicio de Autenticación y Autorización (Vicente - Lógica de Negocio).
    Coordina hashing seguro, emisión de JWT, rotación con detección de reúso
    y mitigación de ataques de fuerza bruta y temporización.
    """

    def __init__(self, db: Session):
        self._db = db
        self._usuario_repo = UsuarioRepository(db)
        self._token_repo = RefreshTokenRepository(db)

    def registrar(self, email: str, password: str, es_admin: bool = False) -> Usuario:
        """Registra una nueva cuenta de usuario asegurando que el email sea único."""
        email_limpio = email.strip().lower()
        if self._usuario_repo.obtener_por_email(email_limpio) is not None:
            raise CorreoYaRegistradoError(email_limpio)

        hash_password = password_hasher.hashear(password)
        usuario = Usuario(
            email=email_limpio,
            password_hash=hash_password,
            activo=True,
            es_admin=es_admin,
        )

        creado = self._usuario_repo.crear(usuario)
        self._db.commit()
        return creado

    def iniciar_sesion(self, email: str, password: str) -> tuple[str, str, Usuario]:
        """
        Inicia sesión validando credenciales de forma resistente a ataques de temporización.
        Retorna (access_token, raw_refresh_token, usuario).
        """
        email_limpio = email.strip().lower()
        usuario = self._usuario_repo.obtener_por_email(email_limpio)
        ahora = datetime.now(UTC)

        # 1. Mitigación de timing attack: si el usuario no existe, consumir CPU con hash ficticio
        if usuario is None:
            password_hasher.consumir_tiempo_ficticio(password)
            raise CredencialesInvalidasError("Credenciales incorrectas")

        # 2. Verificar si la cuenta se encuentra bloqueada temporalmente
        if usuario.esta_bloqueado(ahora):
            raise CuentaBloqueadaError(
                "La cuenta se encuentra temporalmente bloqueada por múltiples intentos fallidos. Intente más tarde."
            )

        # 3. Verificar si la cuenta está activa
        if not usuario.activo:
            raise CuentaInactivaError("La cuenta está desactivada. Contacte con un administrador.")

        # 4. Verificar contraseña
        if not password_hasher.verificar(password, usuario.password_hash):
            usuario.registrar_fallo(ahora)
            self._usuario_repo.actualizar(usuario)
            self._db.commit()
            raise CredencialesInvalidasError("Credenciales incorrectas")

        # 5. Éxito: restablecer intentos fallidos
        usuario.registrar_exito()
        self._usuario_repo.actualizar(usuario)

        # 6. Emitir tokens
        access_token, raw_refresh = self._emitir_par_tokens(usuario, ahora)
        self._db.commit()

        return access_token, raw_refresh, usuario

    def _emitir_par_tokens(self, usuario: Usuario, ahora: datetime, familia_id: str | None = None) -> tuple[str, str]:
        access_token = jwt_service.emitir_access_token(
            usuario_id=usuario.id_usuario,
            email=usuario.email,
            es_admin=usuario.es_admin,
            token_version=usuario.token_version,
        )

        raw_refresh = generar_token_opaco()
        hash_refresh = hashear_token_opaco(raw_refresh)
        familia = familia_id or str(uuid.uuid4())
        expira_en = ahora + timedelta(days=security_config.REFRESH_TOKEN_DIAS)

        refresh_token = RefreshToken(
            usuario_id=usuario.id_usuario,
            token_hash=hash_refresh,
            familia_id=familia,
            expira_en=expira_en,
        )
        self._token_repo.crear(refresh_token)

        return access_token, raw_refresh

    def renovar(self, refresh_token_opaco: str) -> tuple[str, str, Usuario]:
        """
        Renovación de tokens con Rotación y Detección de Reúso (Familia de Tokens).
        Si se intenta reutilizar un token revocado, se revoca inmediatamente toda la familia
        y se invalida la versión de token del usuario.
        """
        if not refresh_token_opaco:
            raise NoAutenticadoError("No se proporcionó token de renovación")

        ahora = datetime.now(UTC)
        hash_enviado = hashear_token_opaco(refresh_token_opaco)
        token_almacenado = self._token_repo.obtener_por_hash(hash_enviado)

        if token_almacenado is None:
            raise TokenInvalidoError("Token de renovación no válido")

        # DETECCIÓN DE REÚSO: Si ya fue revocado, posible ataque de repetición / token robado
        if token_almacenado.revocado_en is not None:
            self._token_repo.revocar_familia(token_almacenado.familia_id, ahora)
            usuario = self._usuario_repo.obtener_por_id(token_almacenado.usuario_id)
            if usuario:
                usuario.invalidar_sesiones()
                self._usuario_repo.actualizar(usuario)
            self._db.commit()
            raise TokenInvalidoError(
                "Alerta de seguridad: se detectó un intento de reutilización de sesión. "
                "Todas las sesiones asociadas han sido canceladas."
            )

        # Verificar vigencia por fecha de expiración
        if not token_almacenado.esta_vigente(ahora):
            raise TokenExpiradoError("El token de sesión ha expirado. Inicie sesión nuevamente.")

        usuario = self._usuario_repo.obtener_por_id(token_almacenado.usuario_id)
        if usuario is None or not usuario.activo:
            raise CuentaInactivaError("Usuario no disponible o inactivo")

        # ROTACIÓN: revocar token anterior y emitir uno nuevo manteniendo la misma familia
        nuevo_raw_refresh = generar_token_opaco()
        nuevo_hash_refresh = hashear_token_opaco(nuevo_raw_refresh)
        expira_en = ahora + timedelta(days=security_config.REFRESH_TOKEN_DIAS)

        nuevo_token = RefreshToken(
            usuario_id=usuario.id_usuario,
            token_hash=nuevo_hash_refresh,
            familia_id=token_almacenado.familia_id,
            expira_en=expira_en,
        )

        self._token_repo.rotar(hash_enviado, nuevo_token, ahora)

        access_token = jwt_service.emitir_access_token(
            usuario_id=usuario.id_usuario,
            email=usuario.email,
            es_admin=usuario.es_admin,
            token_version=usuario.token_version,
        )

        self._db.commit()
        return access_token, nuevo_raw_refresh, usuario

    def cerrar_sesion(self, refresh_token_opaco: str | None) -> None:
        """Cierra la sesión actual revocando su refresh token."""
        if refresh_token_opaco:
            ahora = datetime.now(UTC)
            hash_token = hashear_token_opaco(refresh_token_opaco)
            self._token_repo.revocar_por_hash(hash_token, ahora)
            self._db.commit()

    def cerrar_todas_las_sesiones(self, usuario_id: int) -> None:
        """Cierra todas las sesiones del usuario e incrementa token_version para anular access tokens."""
        ahora = datetime.now(UTC)
        self._token_repo.revocar_todos_de_usuario(usuario_id, ahora)
        usuario = self._usuario_repo.obtener_por_id(usuario_id)
        if usuario:
            usuario.invalidar_sesiones()
            self._usuario_repo.actualizar(usuario)
        self._db.commit()

    def solicitar_recuperacion(self, email: str) -> str | None:
        """
        Genera un JWT firmado de un solo uso (propósito "recuperacion") para restablecer la contraseña.
        Protegido contra enumeración de usuarios: si la cuenta no existe o está inactiva
        retorna None sin revelar nada. El jti del token se guarda hasheado para marcarlo como usado.
        """
        email_limpio = email.strip().lower()
        usuario = self._usuario_repo.obtener_por_email(email_limpio)

        if usuario is None or not usuario.activo:
            password_hasher.consumir_tiempo_ficticio("ficticio_para_recuperacion")
            return None

        token, jti, expira_en = jwt_service.emitir_token_recuperacion(usuario.id_usuario)

        token_rec = TokenRecuperacion(
            usuario_id=usuario.id_usuario,
            token_hash=hashear_token_opaco(jti),
            expira_en=expira_en,
        )
        self._token_repo.crear_token_recuperacion(token_rec)
        self._db.commit()

        return token

    def emitir_token_recuperacion_ficticio(self) -> str:
        """
        Token con firma válida pero sin registro en BD (nunca podrá usarse). Permite que la
        respuesta sea idéntica exista o no la cuenta cuando el token se expone en modo desarrollo.
        """
        token, _, _ = jwt_service.emitir_token_recuperacion(usuario_id=0)
        return token

    def restablecer_password(self, token: str, nueva_password: str) -> None:
        """
        Restablece la contraseña validando el JWT de recuperación (firma, vigencia, propósito)
        y que su jti esté registrado, vigente y sin usar.
        """
        ahora = datetime.now(UTC)
        mensaje_invalido = "El token de restablecimiento es inválido o ya ha expirado"

        try:
            payload = jwt_service.decodificar_token(token, tipo_esperado=TIPO_RECUPERACION)
        except TokenInvalidoError:
            # Incluye token expirado, manipulado o emitido para otro propósito.
            raise TokenRecuperacionInvalidoError(mensaje_invalido)

        hash_token = hashear_token_opaco(payload["jti"])
        token_rec = self._token_repo.obtener_token_recuperacion_por_hash(hash_token)

        if token_rec is None or not token_rec.esta_vigente(ahora):
            raise TokenRecuperacionInvalidoError(mensaje_invalido)

        # El sujeto firmado debe coincidir con el usuario al que se emitió el token.
        if str(token_rec.usuario_id) != payload["sub"]:
            raise TokenRecuperacionInvalidoError(mensaje_invalido)

        usuario = self._usuario_repo.obtener_por_id(token_rec.usuario_id)
        if usuario is None or not usuario.activo:
            raise TokenRecuperacionInvalidoError("Usuario no válido para restablecimiento")

        # Actualizar contraseña
        usuario.password_hash = password_hasher.hashear(nueva_password)
        usuario.registrar_exito()
        usuario.invalidar_sesiones()
        self._usuario_repo.actualizar(usuario)

        # Invalidar el token de recuperación y todas las sesiones abiertas
        self._token_repo.marcar_token_recuperacion_usado(hash_token)
        self._token_repo.revocar_todos_de_usuario(usuario.id_usuario, ahora)

        self._db.commit()

    def asegurar_admin_inicial(self) -> Usuario:
        """Crea el usuario administrador si no existe al arrancar la aplicación."""
        admin_email = security_config.ADMIN_EMAIL.strip().lower()
        admin = self._usuario_repo.obtener_por_email(admin_email)
        if admin is None:
            admin = Usuario(
                email=admin_email,
                password_hash=password_hasher.hashear(security_config.ADMIN_PASSWORD),
                activo=True,
                es_admin=True,
            )
            admin = self._usuario_repo.crear(admin)
            self._db.commit()
        return admin
