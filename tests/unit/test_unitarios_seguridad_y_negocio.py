from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.core.errors import (
    ClienteTieneArriendoActivoError,
    DemasiadasSolicitudesError,
    FechaDevolucionInvalidaError,
    SolicitudInvalidaError,
    TokenExpiradoError,
    TokenInvalidoError,
    VideojuegoNoDisponibleError,
)
from app.domain.arriendo import Arriendo
from app.infrastructure.security.jwt_service import TIPO_RECUPERACION, jwt_service
from app.infrastructure.security.password_hasher import password_hasher
from app.infrastructure.security.rate_limiter import (
    LimitadorSolicitudes,
    limitador_recuperacion,
    verificar_limite_recuperacion,
)
from app.infrastructure.security.refresh_token_util import (
    generar_token_opaco,
    hashear_token_opaco,
)
from app.schemas.auth import RegistroDTO, RestablecerPasswordDTO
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
    assert payload["type"] == "access"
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
def test_jwt_recuperacion_tiene_proposito_exclusivo():
    token, jti, expira_en = jwt_service.emitir_token_recuperacion(usuario_id=7)

    # Se acepta solo cuando se espera explícitamente el propósito de recuperación
    payload = jwt_service.decodificar_token(token, tipo_esperado=TIPO_RECUPERACION)
    assert payload["sub"] == "7"
    assert payload["type"] == "recuperacion"
    assert payload["jti"] == jti
    assert "exp" in payload

    # No sirve como access token (no puede usarse para autenticarse en la API)
    with pytest.raises(TokenInvalidoError):
        jwt_service.decodificar_token(token)

    # Un access token tampoco sirve para restablecer contraseña
    access = jwt_service.emitir_access_token(usuario_id=7, email="a@b.cl", es_admin=False, token_version=0)
    with pytest.raises(TokenInvalidoError):
        jwt_service.decodificar_token(access, tipo_esperado=TIPO_RECUPERACION)

    assert expira_en is not None


@pytest.mark.unit
def test_jwt_recuperacion_expirado_se_rechaza():
    token, _, _ = jwt_service.emitir_token_recuperacion(usuario_id=7, duracion_horas=-1)
    with pytest.raises(TokenExpiradoError):
        jwt_service.decodificar_token(token, tipo_esperado=TIPO_RECUPERACION)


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
# POLÍTICA DE CONTRASEÑA Y LÍMITE DE SOLICITUDES
# =========================================================
@pytest.mark.unit
def test_politica_password_minimo_12_en_registro_y_restablecimiento():
    clave_11 = "Clave12345!"
    clave_12 = "Clave123456!"
    assert len(clave_11) == 11
    assert len(clave_12) == 12

    with pytest.raises(ValidationError):
        RegistroDTO(email="a@b.cl", password=clave_11)
    with pytest.raises(ValidationError):
        RestablecerPasswordDTO(token="x" * 20, nueva_password=clave_11)

    assert RegistroDTO(email="a@b.cl", password=clave_12).password == clave_12
    assert RestablecerPasswordDTO(token="x" * 20, nueva_password=clave_12).nueva_password == clave_12


@pytest.mark.unit
def test_limitador_solicitudes_bloquea_al_superar_el_maximo():
    limitador = LimitadorSolicitudes(maximo=2, ventana_segundos=60)
    assert limitador.intentar("a@b.cl") is True
    assert limitador.intentar("a@b.cl") is True
    assert limitador.intentar("a@b.cl") is False
    # Otra clave tiene su propio contador
    assert limitador.intentar("otro@b.cl") is True

    limitador.reiniciar()
    assert limitador.intentar("a@b.cl") is True


@pytest.mark.unit
def test_verificar_limite_recuperacion_lanza_429():
    limitador_recuperacion.reiniciar()
    maximo = limitador_recuperacion._maximo
    for _ in range(maximo):
        verificar_limite_recuperacion("Victima@Retrogames.Test")
    with pytest.raises(DemasiadasSolicitudesError) as exc:
        verificar_limite_recuperacion("victima@retrogames.test")
    assert exc.value.status_code == 429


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
