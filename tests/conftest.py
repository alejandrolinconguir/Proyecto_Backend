import os

# Garantiza variables mínimas antes de importar app.infrastructure.database
os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5433")
os.environ.setdefault("POSTGRES_DB", "retrogames_test")
# Secretos obligatorios de seguridad: solo valores de prueba, nunca de un sistema real.
os.environ.setdefault("JWT_SECRET", "clave_secreta_pruebas_retrogames_suficientemente_larga_123456")
os.environ.setdefault("ADMIN_PASSWORD", "AdminPruebas12345!")
# Los tests de recuperación leen el token desde la respuesta (sustituye al correo).
os.environ["RECUPERACION_EXPONER_TOKEN"] = "true"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.domain.usuario import Usuario
from app.infrastructure.database import Base, get_db
from app.infrastructure.security.jwt_service import jwt_service
from app.infrastructure.security.password_hasher import password_hasher
from app.infrastructure.security.rate_limiter import limitador_recuperacion
from app.main import app
from app.repositories.usuario_repository import UsuarioRepository

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5433/retrogames_test",
)

engine_test = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)


@pytest.fixture(autouse=True)
def reiniciar_limitador_recuperacion():
    """El limitador vive en memoria: se vacía para que ningún test dependa de otro."""
    limitador_recuperacion.reiniciar()
    yield
    limitador_recuperacion.reiniciar()


@pytest.fixture(scope="session")
def preparar_esquema_pruebas():
    """Crea el esquema limpio al iniciar la sesión de pruebas y lo elimina al finalizar."""
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)


@pytest.fixture
def db_session(preparar_esquema_pruebas):
    """Provee una sesión limpia de PostgreSQL por cada test de integración/E2E."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        with engine_test.begin() as conn:
            for table in reversed(Base.metadata.sorted_tables):
                conn.execute(text(f'TRUNCATE TABLE "{table.name}" RESTART IDENTITY CASCADE'))


@pytest.fixture
def client(db_session):
    """Cliente HTTP externo (TestClient) conectado a la BD de pruebas aislada."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def usuario_normal(db_session) -> Usuario:
    repo = UsuarioRepository(db_session)
    usuario = Usuario(
        email="cliente@retrogames.test",
        password_hash=password_hasher.hashear("ClienteSegura123!"),
        activo=True,
        es_admin=False,
    )
    creado = repo.crear(usuario)
    db_session.commit()
    return creado


@pytest.fixture
def usuario_admin(db_session) -> Usuario:
    repo = UsuarioRepository(db_session)
    existente = repo.obtener_por_email("admin@retrogames.test")
    if existente is not None:
        return existente
    admin = Usuario(
        email="admin@retrogames.test",
        password_hash=password_hasher.hashear("AdminSegura123!"),
        activo=True,
        es_admin=True,
    )
    creado = repo.crear(admin)
    db_session.commit()
    return creado


@pytest.fixture
def auth_headers_user(usuario_normal) -> dict[str, str]:
    token = jwt_service.emitir_access_token(
        usuario_id=usuario_normal.id_usuario,
        email=usuario_normal.email,
        es_admin=usuario_normal.es_admin,
        token_version=usuario_normal.token_version,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def auth_headers_admin(usuario_admin) -> dict[str, str]:
    token = jwt_service.emitir_access_token(
        usuario_id=usuario_admin.id_usuario,
        email=usuario_admin.email,
        es_admin=usuario_admin.es_admin,
        token_version=usuario_admin.token_version,
    )
    return {"Authorization": f"Bearer {token}"}
