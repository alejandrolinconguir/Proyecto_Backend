from fastapi import (  # el Query Porque los parámetros que queremos recibir vienen desde la URL.
    APIRouter,
    Depends,
    Query,
)
from sqlalchemy.orm import Session

from app.infrastructure.database import get_db
from app.routers.dependencies import get_usuario_actual
from app.schemas.error import respuestas_error
from app.schemas.videojuego import (
    VideojuegoCreate,
    VideojuegoPaginadoResponse,
    VideojuegoResponse,
    VideojuegoUpdate,
)
from app.services import videojuego_service

router = APIRouter(  # esta parte le dice al FastAPI que estos end-point son del recuerso videojuegos
    prefix="/videojuegos", tags=["Videojuegos"]
)


@router.get(
    "/",
    response_model=VideojuegoPaginadoResponse,
    responses=respuestas_error(400, 422),
)
def obtener_videojuegos(
    id_categoria: int | None = Query(None, gt=0),  # el usuario puede mandar cate pero no es obligatorio :v
    plataforma: str | None = Query(None),
    estado: str | None = Query(None),  # los demas parametros nos ayudan a defenir mas opciones para ordenar
    orden: str | None = Query(None),
    pagina: int = Query(1, ge=1),
    limite: int = Query(10, ge=1, le=100),  # aqui mostra 1 por pagina y solo seran un total de 100
    db: Session = Depends(get_db),
):

    return videojuego_service.obtener_videojuegos(
        db,
        id_categoria=id_categoria,
        plataforma=plataforma,
        estado=estado,
        orden=orden,
        pagina=pagina,
        limite=limite,
    )


# aqui crea una ruta GET que recibe un ID desde la URL
@router.get(
    "/{id_videojuego}",
    response_model=VideojuegoResponse,
    responses=respuestas_error(404, 422),
)
def obtener_videojuego(id_videojuego: int, db: Session = Depends(get_db)):
    return videojuego_service.obtener_videojuego_por_id(db, id_videojuego)


# recive el numero y manda la ID al Service


# aqui le esta diciendo la estructura que debe seguir y pues el lo que devolvera cuando salga bn
@router.post(
    "/",
    response_model=VideojuegoResponse,
    status_code=201,
    dependencies=[Depends(get_usuario_actual)],
    responses=respuestas_error(401, 404, 422),
)
def crear_videojuego(datos: VideojuegoCreate, db: Session = Depends(get_db)):
    return videojuego_service.crear_videojuego(db, datos)


# El Json que es manda se guarda aqui
@router.patch(
    "/{id_videojuego}",
    response_model=VideojuegoResponse,
    dependencies=[Depends(get_usuario_actual)],
    responses=respuestas_error(401, 404, 422),
)
def actualizar_videojuego(id_videojuego: int, datos: VideojuegoUpdate, db: Session = Depends(get_db)):
    return videojuego_service.actualizar_videojuego(db, id_videojuego, datos)


@router.delete(
    "/{id_videojuego}",
    status_code=204,
    dependencies=[Depends(get_usuario_actual)],
    responses=respuestas_error(401, 404, 409, 422),
)
def eliminar_videojuego(id_videojuego: int, db: Session = Depends(get_db)):
    return videojuego_service.eliminar_videojuego(db, id_videojuego)
