import pytest


@pytest.mark.e2e
def test_e2e_escenario_1_acceso_operacion_protegida_y_logout(client, auth_headers_admin):
    """
    Escenario E2E 1 (Pauta 5.7):
    Registrar cuenta -> login -> operación protegida de consulta -> logout -> renovación rechazada.
    """
    # 1. Registro de usuario
    res_reg = client.post(
        "/auth/registro",
        json={
            "email": "e2e_user@retrogames.test",
            "password": "PasswordE2ESegura123!",
        },
    )
    assert res_reg.status_code == 201
    assert res_reg.json()["email"] == "e2e_user@retrogames.test"

    # 2. Login (recibe Bearer access_token y cookie HttpOnly refresh_token)
    res_login = client.post(
        "/auth/login",
        json={
            "email": "e2e_user@retrogames.test",
            "password": "PasswordE2ESegura123!",
        },
    )
    assert res_login.status_code == 200
    access_token = res_login.json()["access_token"]
    assert "refresh_token" in res_login.cookies

    headers_user = {"Authorization": f"Bearer {access_token}"}

    # 3. Operación protegida de consulta de perfil y catálogo
    res_me = client.get("/auth/me", headers=headers_user)
    assert res_me.status_code == 200
    assert res_me.json()["email"] == "e2e_user@retrogames.test"

    res_juegos = client.get("/videojuegos/", headers=headers_user)
    assert res_juegos.status_code == 200

    # 4. Logout (revoca refresh token y limpia cookie)
    res_logout = client.post("/auth/logout")
    assert res_logout.status_code == 200

    # 5. Intentar renovar sesión después del logout debe fallar (401)
    res_refresh = client.post("/auth/refresh")
    assert res_refresh.status_code == 401


@pytest.mark.e2e
def test_e2e_escenario_2_recuperacion_password_e_invalidacion_sesiones(client):
    """
    Escenario E2E 2 (Pauta 5.7):
    Solicitar enlace -> obtener token -> restablecer -> rechazar segundo uso y clave anterior
    -> login con la nueva -> verificar invalidación de sesiones previas.
    """
    # Preparar cuenta e iniciar sesión previa
    client.post(
        "/auth/registro",
        json={
            "email": "e2e_recup@retrogames.test",
            "password": "ClaveOriginal123!",
        },
    )
    res_login_previo = client.post(
        "/auth/login",
        json={
            "email": "e2e_recup@retrogames.test",
            "password": "ClaveOriginal123!",
        },
    )
    token_sesion_previa = res_login_previo.json()["access_token"]

    # 1. Solicitar recuperación
    res_sol = client.post(
        "/auth/recuperar-password",
        json={"email": "e2e_recup@retrogames.test"},
    )
    assert res_sol.status_code == 200
    detalles = res_sol.json().get("detalles") or {}
    token_recuperacion = detalles.get("token_recuperacion_dev")
    assert token_recuperacion is not None

    # 2. Restablecer contraseña con token válido
    res_reset = client.post(
        "/auth/restablecer-password",
        json={
            "token": token_recuperacion,
            "nueva_password": "ClaveRestablecida2026!",
        },
    )
    assert res_reset.status_code == 200

    # 3. Segundo uso del mismo token de recuperación rechazado
    res_reset_reuso = client.post(
        "/auth/restablecer-password",
        json={
            "token": token_recuperacion,
            "nueva_password": "OtraClaveDistinta2026!",
        },
    )
    assert res_reset_reuso.status_code in (400, 401)

    # 4. Sesión previa (access token emitido antes del reset) queda invalidada por token_version
    res_me_viejo = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token_sesion_previa}"},
    )
    assert res_me_viejo.status_code == 401

    # 5. Contraseña anterior rechazada y nueva contraseña aceptada
    res_login_viejo = client.post(
        "/auth/login",
        json={
            "email": "e2e_recup@retrogames.test",
            "password": "ClaveOriginal123!",
        },
    )
    assert res_login_viejo.status_code == 401

    res_login_nuevo = client.post(
        "/auth/login",
        json={
            "email": "e2e_recup@retrogames.test",
            "password": "ClaveRestablecida2026!",
        },
    )
    assert res_login_nuevo.status_code == 200


@pytest.mark.e2e
def test_e2e_escenario_3_permisos_diferenciados_401_403_200(client, auth_headers_user, auth_headers_admin):
    """
    Escenario E2E 3 (Pauta 5.7):
    Petición sin credencial rechazada (401) -> usuario autenticado sin permiso rechazado (403)
    -> perfil admin autorizado ejecuta la operación y verifica el resultado (200).
    """
    # 1. Sin credencial -> 401 Unauthorized
    res_anon = client.get("/usuarios")
    assert res_anon.status_code == 401

    # 2. Usuario normal (sin rol admin) -> 403 Forbidden
    res_user_forbid = client.get("/usuarios", headers=auth_headers_user)
    assert res_user_forbid.status_code == 403

    # 3. Usuario admin sí tiene permiso -> 200 OK
    res_admin_auth = client.get("/usuarios", headers=auth_headers_admin)
    assert res_admin_auth.status_code == 200
    assert isinstance(res_admin_auth.json(), list)
