from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.core.errors import (
    ClienteTieneArriendoActivoError,
    FechaDevolucionInvalidaError,
    SolicitudInvalidaError,
    TokenExpiradoError,
    TokenInvalidoError,
    VideojuegoNoDisponibleError,
)
from app.domain.arriendo import Arriendo
from app.infrastructure.security.jwt_service import jwt_service
from app.infrastructure.security.password_hasher import password_hasher
from app.infrastructure.security.refresh_token_util import (
    generar_token_opaco,
    hashear_token_opaco,
)
from app.services.arriendo_service import arriendo_service


# =========================================================
# PRUEBAS UNITARIAS DE SEGURIDAD Y CRIPTOGRAFÍA (AISLADAS)
# =========================================================
@pytest.mark.unit
def test_password_hasher_argon2id_y_timing_ficticio():
    clave_plana = "SuperClaveSegura2026!"
    hash_generado = password_hasher.hashear(clave_plana)

    assert hash_generado != clave_plana
    assert hash_generado.startswith("$argon2id$")
    assert password_hasher.verificar(clave_plana, hash_generado) is True
    assert password_hasher.verificar("ClaveEquivocada99!", hash_generado) is False
    assert password_hasher.consumir_tiempo_ficticio(clave_plana) is False


@pytest.mark.unit
def test_jwt_service_emision_y_decodificacion_valida():
    token = jwt_service.emitir_access_token(
        usuario_id=42,
        email="player@retrogames.test",
        es_admin=False,
        token_version=1,
        duracion_minutos=15,
    )
    payload = jwt_service.decodificar_token(token)

    assert payload["sub"] == "42"
    assert payload["email"] == "player@retrogames.test"
    assert payload["es_admin"] is False
    assert payload["ver"] == 1
    assert "jti" in payload


@pytest.mark.unit
def test_jwt_service_rechaza_token_manipulado_y_expirado():
    # Token manipulado en su firma
    token = jwt_service.emitir_access_token(usuario_id=1, email="a@b.cl", es_admin=True, token_version=0)
    token_alterado = token[:-4] + "XXXX"
    with pytest.raises(TokenInvalidoError):
        jwt_service.decodificar_token(token_alterado)

    # Token expirado (duración negativa)
    token_vencido = jwt_service.emitir_access_token(
        usuario_id=1,
        email="a@b.cl",
        es_admin=False,
        token_version=0,
        duracion_minutos=-5,
    )
    with pytest.raises(TokenExpiradoError):
        jwt_service.decodificar_token(token_vencido)


@pytest.mark.unit
def test_tokens_opacos_aleatoriedad_y_hash_sha256():
    t1 = generar_token_opaco()
    t2 = generar_token_opaco()
    assert t1 != t2
    assert len(t1) >= 32
    h1 = hashear_token_opaco(t1)
    assert h1 != t1
    assert len(h1) == 64
    assert hashear_token_opaco(t1) == h1


# =========================================================
# PRUEBAS UNITARIAS DE REGLAS DE NEGOCIO (CON MOCKS DE BD)
# =========================================================
@pytest.mark.unit
def test_crear_arriendo_rechaza_videojuego_no_disponible():
    db_mock = MagicMock()
    juego_mock = MagicMock()
    juego_mock.esta_disponible.return_value = False
    cliente_mock = MagicMock()

    datos = SimpleNamespace(
        id_cliente=1,
        id_videojuego=10,
        fecha_arriendo=date.today(),
        fecha_devolucion=date.today() + timedelta(days=3),
    )

    with (
        patch(
            "app.services.arriendo_service.videojuego_repository.obtener_por_id",
            return_value=juego_mock,
        ),
        patch("app.services.arriendo_service.obtener_por_id", return_value=cliente_mock),
    ):
        with pytest.raises(VideojuegoNoDisponibleError):
            arriendo_service.crear_arriendo(db_mock, datos)
        db_mock.commit.assert_not_called()


@pytest.mark.unit
def test_crear_arriendo_rechaza_cliente_con_arriendo_activo():
    db_mock = MagicMock()
    juego_mock = MagicMock()
    juego_mock.esta_disponible.return_value = True
    cliente_mock = MagicMock()
    arriendo_previo = MagicMock()

    datos = SimpleNamespace(
        id_cliente=1,
        id_videojuego=10,
        fecha_arriendo=date.today(),
        fecha_devolucion=date.today() + timedelta(days=3),
    )

    with (
        patch(
            "app.services.arriendo_service.videojuego_repository.obtener_por_id",
            return_value=juego_mock,
        ),
        patch("app.services.arriendo_service.obtener_por_id", return_value=cliente_mock),
        patch(
            "app.services.arriendo_service.arriendo_repository.buscar_activo_por_cliente",
            return_value=arriendo_previo,
        ),
    ):
        with pytest.raises(ClienteTieneArriendoActivoError):
            arriendo_service.crear_arriendo(db_mock, datos)
        db_mock.commit.assert_not_called()


@pytest.mark.unit
def test_actualizar_arriendo_rechaza_reactivar_devuelto_y_fecha_invalida():
    db_mock = MagicMock()
    arriendo_devuelto = Arriendo(
        id_arriendo=5,
        id_cliente=1,
        id_videojuego=2,
        fecha_arriendo=date(2026, 11, 20),
        fecha_devolucion=date(2026, 11, 22),
        estado="Devuelto",
    )
    juego_mock = MagicMock()

    with (
        patch(
            "app.services.arriendo_service.arriendo_repository.buscar_por_id",
            return_value=arriendo_devuelto,
        ),
        patch(
            "app.services.arriendo_service.videojuego_repository.obtener_por_id",
            return_value=juego_mock,
        ),
    ):
        # Intentar reactivar un arriendo ya devuelto
        with pytest.raises(SolicitudInvalidaError):
            arriendo_service.actualizar_arriendo(db_mock, 5, SimpleNamespace(fecha_devolucion=None, estado="Activo"))

        # Intentar poner fecha de devolución anterior al arriendo
        with pytest.raises(FechaDevolucionInvalidaError):
            arriendo_service.actualizar_arriendo(
                db_mock,
                5,
                SimpleNamespace(fecha_devolucion=date(2026, 11, 10), estado=None),
            )
