import pytest

from app.core.errors import (
    CorreoYaRegistradoError,
    CredencialesInvalidasError,
    CuentaBloqueadaError,
    TokenInvalidoError,
    TokenRecuperacionInvalidoError,
)
from app.repositories.usuario_repository import UsuarioRepository
from app.services.auth_service import AuthService


@pytest.mark.integration
def test_integracion_registro_y_unicidad_correo(db_session):
    servicio = AuthService(db_session)
    creado = servicio.registrar("  NuevoUsuario@RetroGames.cl ", "PasswordSegura123!")

    assert creado.id_usuario is not None
    assert creado.email == "nuevousuario@retrogames.cl"
    assert creado.password_hash != "PasswordSegura123!"
    assert creado.es_admin is False

    # Intentar registrar el mismo correo debe fallar por unicidad en BD
    with pytest.raises(CorreoYaRegistradoError):
        servicio.registrar("nuevousuario@retrogames.cl", "OtraClaveSegura123!")


@pytest.mark.integration
def test_integracion_login_y_bloqueo_por_fuerza_bruta(db_session):
    servicio = AuthService(db_session)
    servicio.registrar("bruteforce@retrogames.cl", "ClaveCorrecta123!")

    # Intentos fallidos consecutivos disparan bloqueo temporal en dominio/BD
    bloqueado = False
    for _ in range(10):
        try:
            servicio.iniciar_sesion("bruteforce@retrogames.cl", "ClaveIncorrecta99!")
        except CredencialesInvalidasError:
            continue
        except CuentaBloqueadaError:
            bloqueado = True
            break

    assert bloqueado is True


@pytest.mark.integration
def test_integracion_rotacion_refresh_token_y_deteccion_reuso(db_session):
    servicio = AuthService(db_session)
    user_repo = UsuarioRepository(db_session)
    usuario = servicio.registrar("rotacion@retrogames.cl", "ClaveSegura123!")

    _, refresh_1, _ = servicio.iniciar_sesion("rotacion@retrogames.cl", "ClaveSegura123!")

    # 1. Rotación válida: emite refresh_2 y revoca refresh_1
    _, refresh_2, _ = servicio.renovar(refresh_1)
    assert refresh_2 != refresh_1

    # 2. Ataque de repetición (reutilizar refresh_1 ya revocado)
    with pytest.raises(TokenInvalidoError):
        servicio.renovar(refresh_1)

    # 3. Toda la familia fue revocada: refresh_2 también queda invalidado y token_version sube
    with pytest.raises(TokenInvalidoError):
        servicio.renovar(refresh_2)

    usuario_actualizado = user_repo.obtener_por_id(usuario.id_usuario)
    assert usuario_actualizado.token_version >= 1


@pytest.mark.integration
def test_integracion_logout_y_cerrar_todas_las_sesiones(db_session):
    servicio = AuthService(db_session)
    user_repo = UsuarioRepository(db_session)
    usuario = servicio.registrar("sesiones@retrogames.cl", "ClaveSegura123!")

    _, refresh_a, _ = servicio.iniciar_sesion("sesiones@retrogames.cl", "ClaveSegura123!")
    _, refresh_b, _ = servicio.iniciar_sesion("sesiones@retrogames.cl", "ClaveSegura123!")

    # Cerrar sesión individual revoca solo refresh_a
    servicio.cerrar_sesion(refresh_a)
    with pytest.raises(TokenInvalidoError):
        servicio.renovar(refresh_a)

    # Cerrar todas las sesiones revoca refresh_b e incrementa token_version
    servicio.cerrar_todas_las_sesiones(usuario.id_usuario)
    with pytest.raises(TokenInvalidoError):
        servicio.renovar(refresh_b)

    refrescado = user_repo.obtener_por_id(usuario.id_usuario)
    assert refrescado.token_version >= 1


@pytest.mark.integration
def test_integracion_recuperacion_y_restablecimiento_uso_unico(db_session):
    servicio = AuthService(db_session)
    servicio.registrar("recuperar@retrogames.cl", "ClaveAntigua123!")

    # Correo inexistente retorna None sin fallar (anti-enumeración)
    assert servicio.solicitar_recuperacion("noexiste@retrogames.cl") is None

    # Correo real genera un JWT firmado de recuperación (su jti se persiste hasheado en BD)
    token_rec = servicio.solicitar_recuperacion("recuperar@retrogames.cl")
    assert token_rec is not None

    # Primer restablecimiento exitoso
    servicio.restablecer_password(token_rec, "ClaveNueva2026!")

    # Segundo uso del mismo token debe ser rechazado
    with pytest.raises(TokenRecuperacionInvalidoError):
        servicio.restablecer_password(token_rec, "OtraClaveMas2026!")

    # Contraseña anterior ya no funciona
    with pytest.raises(CredencialesInvalidasError):
        servicio.iniciar_sesion("recuperar@retrogames.cl", "ClaveAntigua123!")

    # Nueva contraseña funciona
    access, _, _ = servicio.iniciar_sesion("recuperar@retrogames.cl", "ClaveNueva2026!")
    assert access is not None


@pytest.mark.integration
def test_integracion_restablecer_rechaza_token_de_otro_proposito_o_manipulado(db_session):
    servicio = AuthService(db_session)
    servicio.registrar("proposito@retrogames.cl", "ClaveAntigua123!")
    access, _, _ = servicio.iniciar_sesion("proposito@retrogames.cl", "ClaveAntigua123!")

    # Un access token válido NO sirve para restablecer contraseña
    with pytest.raises(TokenRecuperacionInvalidoError):
        servicio.restablecer_password(access, "ClaveNueva2026!")

    # Token de recuperación con firma alterada es rechazado
    token_rec = servicio.solicitar_recuperacion("proposito@retrogames.cl")
    with pytest.raises(TokenRecuperacionInvalidoError):
        servicio.restablecer_password(token_rec[:-4] + "XXXX", "ClaveNueva2026!")

    # Token con firma válida pero sin registro en BD (ficticio) es rechazado
    with pytest.raises(TokenRecuperacionInvalidoError):
        servicio.restablecer_password(servicio.emitir_token_recuperacion_ficticio(), "ClaveNueva2026!")

    # La contraseña original sigue vigente
    acceso, _, _ = servicio.iniciar_sesion("proposito@retrogames.cl", "ClaveAntigua123!")
    assert acceso is not None


@pytest.mark.integration
def test_integracion_asegurar_admin_inicial_idempotente(db_session):
    servicio = AuthService(db_session)
    admin_1 = servicio.asegurar_admin_inicial()
    admin_2 = servicio.asegurar_admin_inicial()

    assert admin_1.id_usuario == admin_2.id_usuario
    assert admin_1.es_admin is True
