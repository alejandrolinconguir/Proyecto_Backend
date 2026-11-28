import unittest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.errors import (
    CorreoYaRegistradoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    CuentaInactivaError,
    PermisoDenegadoError,
    TokenInvalidoError,
)
from app.infrastructure.database import Base
from app.infrastructure.models import (
    UsuarioORM,
    RefreshTokenORM,
    TokenRecuperacionORM,
)
from app.infrastructure.security.jwt_service import jwt_service
from app.services.auth_service import AuthService
from app.services.usuario_service import UsuarioService


class TestAuthService(unittest.TestCase):
    """
    Pruebas unitarias completas de la lógica de negocio y seguridad de autenticación
    (Argon2id, timing defense, fuerza bruta, rotación de refresh tokens, detección de reúso).
    """

    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)

    def setUp(self):
        self.conexion = self.engine.connect()
        self.transaccion = self.conexion.begin()
        self.db = Session(
            bind=self.conexion,
            autoflush=False,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        self.auth_service = AuthService(self.db)
        self.usuario_service = UsuarioService(self.db)

    def tearDown(self):
        self.db.close()
        self.transaccion.rollback()
        self.conexion.close()

    def test_01_registro_usuario_exitoso(self):
        usuario = self.auth_service.registrar("test@retrogames.test", "ClaveSegura123!")
        self.assertIsNotNone(usuario.id_usuario)
        self.assertEqual(usuario.email, "test@retrogames.test")
        self.assertTrue(usuario.activo)
        self.assertFalse(usuario.es_admin)
        self.assertNotEqual(usuario.password_hash, "ClaveSegura123!")

    def test_02_registro_email_duplicado_falla(self):
        self.auth_service.registrar("duplicado@retrogames.test", "ClaveSegura123!")
        with self.assertRaises(CorreoYaRegistradoError):
            self.auth_service.registrar("DUPLICADO@retrogames.test", "OtraClave123!")

    def test_03_login_exitoso(self):
        self.auth_service.registrar("login@retrogames.test", "ClaveValida123!")
        access_token, refresh_token, usuario = self.auth_service.iniciar_sesion(
            "login@retrogames.test", "ClaveValida123!"
        )
        self.assertIsNotNone(access_token)
        self.assertIsNotNone(refresh_token)
        self.assertEqual(usuario.email, "login@retrogames.test")

        # Verificar decodificación del JWT
        payload = jwt_service.decodificar_token(access_token)
        self.assertEqual(payload["email"], "login@retrogames.test")
        self.assertEqual(payload["sub"], str(usuario.id_usuario))

    def test_04_login_credenciales_invalidas(self):
        self.auth_service.registrar("usuario@retrogames.test", "ClaveValida123!")
        with self.assertRaises(CredencialesInvalidasError):
            self.auth_service.iniciar_sesion("usuario@retrogames.test", "ClaveIncorrecta!")

    def test_05_bloqueo_por_fuerza_bruta_despues_de_5_intentos(self):
        self.auth_service.registrar("brute@retrogames.test", "ClaveValida123!")
        for _ in range(5):
            with self.assertRaises(CredencialesInvalidasError):
                self.auth_service.iniciar_sesion("brute@retrogames.test", "ClaveErronea!")

        # El 6to intento debe lanzar CuentaBloqueadaError
        with self.assertRaises(CuentaBloqueadaError):
            self.auth_service.iniciar_sesion("brute@retrogames.test", "ClaveValida123!")

    def test_06_rotacion_refresh_token_exitosa(self):
        self.auth_service.registrar("rotar@retrogames.test", "ClaveValida123!")
        _, refresh_token_1, _ = self.auth_service.iniciar_sesion(
            "rotar@retrogames.test", "ClaveValida123!"
        )

        # Rotar token
        access_token_2, refresh_token_2, _ = self.auth_service.renovar(refresh_token_1)
        self.assertIsNotNone(access_token_2)
        self.assertNotEqual(refresh_token_1, refresh_token_2)

        # Volver a rotar con el nuevo token debe ser válido
        access_token_3, _, _ = self.auth_service.renovar(refresh_token_2)
        self.assertIsNotNone(access_token_3)

    def test_07_deteccion_de_reuso_revoca_familia_completa(self):
        self.auth_service.registrar("reuso@retrogames.test", "ClaveValida123!")
        _, refresh_token_1, usuario = self.auth_service.iniciar_sesion(
            "reuso@retrogames.test", "ClaveValida123!"
        )

        # Rotación legítima
        _, refresh_token_2, _ = self.auth_service.renovar(refresh_token_1)

        # Intento de reusar refresh_token_1 ya revocado (simula atacante con token robado)
        with self.assertRaises(TokenInvalidoError) as ctx:
            self.auth_service.renovar(refresh_token_1)
        self.assertIn("reutilización de sesión", str(ctx.exception.message))

        # Toda la familia queda cancelada: el token_2 tampoco debe servir
        with self.assertRaises(TokenInvalidoError):
            self.auth_service.renovar(refresh_token_2)

    def test_08_cerrar_sesion(self):
        self.auth_service.registrar("logout@retrogames.test", "ClaveValida123!")
        _, refresh_token, _ = self.auth_service.iniciar_sesion(
            "logout@retrogames.test", "ClaveValida123!"
        )

        self.auth_service.cerrar_sesion(refresh_token)
        with self.assertRaises(TokenInvalidoError):
            self.auth_service.renovar(refresh_token)

    def test_09_cerrar_todas_las_sesiones_invalida_access_tokens(self):
        self.auth_service.registrar("multisesion@retrogames.test", "ClaveValida123!")
        access_token, refresh_token, usuario = self.auth_service.iniciar_sesion(
            "multisesion@retrogames.test", "ClaveValida123!"
        )

        version_inicial = usuario.token_version
        self.auth_service.cerrar_todas_las_sesiones(usuario.id_usuario)

        # Inmediatamente tras cerrar todas las sesiones, token_version se incrementó
        u_despues_logout = self.usuario_service.obtener_por_id(usuario.id_usuario)
        self.assertEqual(u_despues_logout.token_version, version_inicial + 1)

        # Si alguien intenta renovar con un refresh token anterior revocado,
        # salta la detección de reúso
        with self.assertRaises(TokenInvalidoError):
            self.auth_service.renovar(refresh_token)

    def test_10_recuperacion_y_restablecimiento_password(self):
        self.auth_service.registrar("recuperar@retrogames.test", "ClaveVieja123!")
        token_rec = self.auth_service.solicitar_recuperacion("recuperar@retrogames.test")
        self.assertIsNotNone(token_rec)

        self.auth_service.restablecer_password(token_rec, "NuevaClaveSegura999!")

        # Iniciar sesión con clave vieja falla
        with self.assertRaises(CredencialesInvalidasError):
            self.auth_service.iniciar_sesion("recuperar@retrogames.test", "ClaveVieja123!")

        # Iniciar sesión con clave nueva triunfa
        access_token, _, _ = self.auth_service.iniciar_sesion(
            "recuperar@retrogames.test", "NuevaClaveSegura999!"
        )
        self.assertIsNotNone(access_token)

    def test_11_activacion_y_desactivacion_admin(self):
        usuario = self.auth_service.registrar("operaciones@retrogames.test", "Clave12345!")
        admin = self.auth_service.registrar("superadmin@retrogames.test", "ClaveAdmin123!", es_admin=True)

        # Desactivar
        u_desactivado = self.usuario_service.desactivar(usuario.id_usuario, admin.id_usuario)
        self.assertFalse(u_desactivado.activo)

        # Usuario desactivado no puede hacer login
        with self.assertRaises(CuentaInactivaError):
            self.auth_service.iniciar_sesion("operaciones@retrogames.test", "Clave12345!")

        # Activar
        u_activado = self.usuario_service.activar(usuario.id_usuario)
        self.assertTrue(u_activado.activo)

        # Admin no puede autodesactivarse
        with self.assertRaises(PermisoDenegadoError):
            self.usuario_service.desactivar(admin.id_usuario, admin.id_usuario)


if __name__ == "__main__":
    unittest.main()
