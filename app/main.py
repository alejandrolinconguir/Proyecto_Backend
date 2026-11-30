import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.core.error_handlers import registrar_manejadores_errores
from app.infrastructure.database import SessionLocal
from app.routers import arriendos, auth, categoria, clientes, usuarios, videojuegos
from app.services.auth_service import AuthService


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Asegurar usuario administrador inicial
    try:
        with SessionLocal() as db:
            AuthService(db).asegurar_admin_inicial()
    except SQLAlchemyError as exc:
        logging.warning("Omitiendo seed inicial de admin (BD aún sin migrar): %s", exc)
    yield


app = FastAPI(
    title="RetroGames API",
    description="API para la gestión de videojuegos, clientes, categorías, arriendos y autenticación.",
    version="1.0.0",
    lifespan=lifespan,
)

# Configuración de CORS permitiendo cookies y cabeceras de autorización
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Manejo centralizado de errores
registrar_manejadores_errores(app)


# Registro de los routers
app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(videojuegos.router)
app.include_router(categoria.router)
app.include_router(arriendos.router)
app.include_router(clientes.router)


@app.get("/")
def inicio():
    return {"mensaje": "RetroGames API funcionando"}
