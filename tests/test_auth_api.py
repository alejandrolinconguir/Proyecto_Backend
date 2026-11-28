import unittest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.infrastructure.database import Base, get_db
from app.infrastructure.models import (
    UsuarioORM,
    RefreshTokenORM,
    TokenRecuperacionORM,
)
from app.main import app
from app.services.auth_service import AuthService


class TestAuthAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(cls.engine)

        def override_get_db():
            db = Session(bind=cls.engine, autoflush=False, expire_on_commit=False)
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def test_01_flujo_completo_api_autenticacion(self):
        # 1. Registro
        reg_resp = self.client.post(
            "/auth/registro",
            json={"email": "jugador1@retrogames.test", "password": "Password123!"},
        )
        self.assertEqual(reg_resp.status_code, 201)
        data_reg = reg_resp.json()
        self.assertEqual(data_reg["email"], "jugador1@retrogames.test")
        self.assertFalse(data_reg["es_admin"])

        # 2. Login
        login_resp = self.client.post(
            "/auth/login",
            json={"email": "jugador1@retrogames.test", "password": "Password123!"},
        )
        self.assertEqual(login_resp.status_code, 200)
        data_login = login_resp.json()
        access_token = data_login["access_token"]
        self.assertIsNotNone(access_token)
        # Verificar cookie HttpOnly refresh_token
        self.assertIn("refresh_token", login_resp.cookies)

        # 3. Consultar /auth/me sin token -> 401
        me_unauth = self.client.get("/auth/me")
        self.assertEqual(me_unauth.status_code, 401)

        # 4. Consultar /auth/me con token Bearer -> 200
        me_resp = self.client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        self.assertEqual(me_resp.status_code, 200)
        self.assertEqual(me_resp.json()["email"], "jugador1@retrogames.test")

        # 5. Intentar acceder a ruta de administración /usuarios siendo usuario normal -> 403
        admin_resp = self.client.get(
            "/usuarios",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        self.assertEqual(admin_resp.status_code, 403)

        # 6. Rotación en /auth/refresh usando cookie
        cookie_val = login_resp.cookies.get("refresh_token")
        refresh_resp = self.client.post(
            "/auth/refresh",
            cookies={"refresh_token": cookie_val},
        )
        self.assertEqual(refresh_resp.status_code, 200)
        nuevo_access = refresh_resp.json()["access_token"]
        self.assertIsNotNone(nuevo_access)

        # 7. Logout
        logout_resp = self.client.post(
            "/auth/logout",
            cookies={"refresh_token": refresh_resp.cookies.get("refresh_token")},
        )
        self.assertEqual(logout_resp.status_code, 200)


if __name__ == "__main__":
    unittest.main()
