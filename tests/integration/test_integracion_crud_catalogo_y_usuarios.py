from datetime import date, timedelta

import pytest


@pytest.mark.integration
def test_crud_completo_categorias_y_errores(client, auth_headers_admin):
    # 1. Crear categoría válida (estado: Activa/Inactiva)
    res_crear = client.post(
        "/categorias/",
        json={
            "nombre": "Plataformas 16-bit",
            "descripcion": "Juegos clásicos de plataformas",
            "edad_minima": 7,
            "estado": "Activa",
        },
        headers=auth_headers_admin,
    )
    assert res_crear.status_code == 201
    cat_id = res_crear.json()["id_categoria"]

    # 2. Duplicado debe fallar con 409
    res_dup = client.post(
        "/categorias/",
        json={
            "nombre": "Plataformas 16-bit",
            "descripcion": "Duplicada",
            "edad_minima": 7,
            "estado": "Activa",
        },
        headers=auth_headers_admin,
    )
    assert res_dup.status_code == 409

    # 3. Listar con filtros, ordenamiento y paginación (respuesta paginada con "items")
    res_listar = client.get("/categorias/?estado=Activa&ordenar_por=nombre&direccion=asc&pagina=1&limite=10")
    assert res_listar.status_code == 200
    assert len(res_listar.json()["items"]) >= 1

    # 4. Ordenamiento inválido debe devolver 400
    res_orden_malo = client.get("/categorias/?ordenar_por=campo_inexistente")
    assert res_orden_malo.status_code == 400

    # 5. Obtener por ID y 404 inexistente
    assert client.get(f"/categorias/{cat_id}").status_code == 200
    assert client.get("/categorias/99999").status_code == 404

    # 6. Actualizar categoría (PUT con campos completos)
    res_upd = client.put(
        f"/categorias/{cat_id}",
        json={
            "nombre": "Plataformas 16-bit",
            "descripcion": "Actualizada",
            "edad_minima": 10,
            "estado": "Inactiva",
        },
        headers=auth_headers_admin,
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["descripcion"] == "Actualizada"

    # 7. Eliminar categoría
    assert client.delete(f"/categorias/{cat_id}", headers=auth_headers_admin).status_code == 204
    assert client.get(f"/categorias/{cat_id}").status_code == 404


@pytest.mark.integration
def test_crud_completo_clientes_y_validaciones(client, auth_headers_admin):
    # 1. Crear cliente válido
    res_crear = client.post(
        "/clientes/",
        json={
            "nombre": "Camila",
            "apellido": "Soto",
            "correo": "camila.soto@retrogames.cl",
            "telefono": "+56912345678",
        },
        headers=auth_headers_admin,
    )
    assert res_crear.status_code == 201
    cliente_id = res_crear.json()["id_cliente"]

    # 2. Correo duplicado devuelve 409 y correo mal formado devuelve 422
    res_dup = client.post(
        "/clientes/",
        json={
            "nombre": "Otra",
            "apellido": "Persona",
            "correo": "camila.soto@retrogames.cl",
            "telefono": "+56987654321",
        },
        headers=auth_headers_admin,
    )
    assert res_dup.status_code == 409

    res_invalido = client.post(
        "/clientes/",
        json={
            "nombre": "Malo",
            "apellido": "Test",
            "correo": "correo-sin-arroba",
            "telefono": "123",
        },
        headers=auth_headers_admin,
    )
    assert res_invalido.status_code == 422

    # 3. Listar, obtener por ID y 404
    assert len(client.get("/clientes/", headers=auth_headers_admin).json()) == 1
    assert client.get(f"/clientes/{cliente_id}", headers=auth_headers_admin).status_code == 200
    assert client.get("/clientes/99999", headers=auth_headers_admin).status_code == 404

    # 4. Actualizar (PATCH) y eliminar cliente
    res_upd = client.patch(
        f"/clientes/{cliente_id}",
        json={"nombre": "Camila", "apellido": "Soto Pérez", "telefono": "+56911112222"},
        headers=auth_headers_admin,
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["apellido"] == "Soto Pérez"

    assert client.delete(f"/clientes/{cliente_id}", headers=auth_headers_admin).status_code == 204


@pytest.mark.integration
def test_crud_videojuegos_y_flujo_arriendos_http(client, auth_headers_admin):
    # 1. Crear categoría base
    cat = client.post(
        "/categorias/",
        json={
            "nombre": "RPG Clásico",
            "descripcion": "Rol japonés",
            "edad_minima": 12,
            "estado": "Activa",
        },
        headers=auth_headers_admin,
    ).json()
    cat_id = cat["id_categoria"]

    # 2. Crear videojuego válido y validar errores (categoría inexistente 404, año futuro 422)
    res_vj = client.post(
        "/videojuegos/",
        json={
            "titulo": "Chrono Trigger",
            "plataforma": "SNES",
            "año_lanzamiento": 1995,
            "id_categoria": cat_id,
        },
        headers=auth_headers_admin,
    )
    assert res_vj.status_code == 201
    vj_id = res_vj.json()["id_videojuego"]

    assert (
        client.post(
            "/videojuegos/",
            json={
                "titulo": "Sin Cat",
                "plataforma": "N64",
                "año_lanzamiento": 1998,
                "id_categoria": 99999,
            },
            headers=auth_headers_admin,
        ).status_code
        == 404
    )

    assert (
        client.post(
            "/videojuegos/",
            json={
                "titulo": "Futuro",
                "plataforma": "PS5",
                "año_lanzamiento": 2099,
                "id_categoria": cat_id,
            },
            headers=auth_headers_admin,
        ).status_code
        == 422
    )

    # 3. Listar con filtros, ordenamiento y actualizar videojuego
    res_list = client.get(f"/videojuegos/?id_categoria={cat_id}&plataforma=SNES&estado=Disponible&ordenar_por=titulo")
    assert res_list.status_code == 200
    assert len(res_list.json()["items"]) == 1

    res_upd = client.patch(
        f"/videojuegos/{vj_id}",
        json={"titulo": "Chrono Trigger (USA)"},
        headers=auth_headers_admin,
    )
    assert res_upd.status_code == 200

    # 4. Crear cliente y ejecutar flujo completo de arriendo + devolución por HTTP
    cli = client.post(
        "/clientes/",
        json={
            "nombre": "Diego",
            "apellido": "Muñoz",
            "correo": "diego@retrogames.cl",
            "telefono": "+56955554444",
        },
        headers=auth_headers_admin,
    ).json()
    cli_id = cli["id_cliente"]

    hoy = date.today().isoformat()
    manana = (date.today() + timedelta(days=5)).isoformat()

    res_arr = client.post(
        "/arriendos/",
        json={
            "id_cliente": cli_id,
            "id_videojuego": vj_id,
            "fecha_arriendo": hoy,
            "fecha_devolucion": manana,
        },
        headers=auth_headers_admin,
    )
    assert res_arr.status_code == 201
    arr_id = res_arr.json()["id_arriendo"]

    assert len(client.get("/arriendos/", headers=auth_headers_admin).json()) == 1
    assert client.get(f"/arriendos/{arr_id}", headers=auth_headers_admin).status_code == 200

    # Devolver arriendo y eliminar registros
    res_dev = client.patch(
        f"/arriendos/{arr_id}",
        json={"estado": "Devuelto"},
        headers=auth_headers_admin,
    )
    assert res_dev.status_code == 200
    assert res_dev.json()["estado"] == "Devuelto"

    assert client.delete(f"/arriendos/{arr_id}", headers=auth_headers_admin).status_code == 204
    assert client.delete(f"/videojuegos/{vj_id}", headers=auth_headers_admin).status_code == 204


@pytest.mark.integration
def test_endpoints_de_negocio_exigen_autenticacion(client, auth_headers_admin):
    # Operaciones de modificación sin token -> 401
    assert client.post("/categorias/", json={"nombre": "X"}).status_code == 401
    assert client.put("/categorias/1", json={"nombre": "X"}).status_code == 401
    assert client.delete("/categorias/1").status_code == 401
    assert client.post("/videojuegos/", json={"titulo": "X"}).status_code == 401
    assert client.patch("/videojuegos/1", json={"titulo": "X"}).status_code == 401
    assert client.delete("/videojuegos/1").status_code == 401

    # Recursos con datos personales: también la lectura exige sesión
    assert client.get("/clientes/").status_code == 401
    assert client.get("/clientes/1").status_code == 401
    assert client.post("/clientes/", json={"nombre": "X"}).status_code == 401
    assert client.get("/arriendos/").status_code == 401
    assert client.delete("/arriendos/1").status_code == 401

    # Token manipulado -> 401
    token_malo = {"Authorization": "Bearer " + auth_headers_admin["Authorization"][-20:]}
    assert client.get("/clientes/", headers=token_malo).status_code == 401

    # La lectura del catálogo sigue siendo pública
    assert client.get("/categorias/").status_code == 200
    assert client.get("/videojuegos/").status_code == 200

    # Con token válido la operación protegida funciona
    assert client.get("/clientes/", headers=auth_headers_admin).status_code == 200


@pytest.mark.integration
def test_gestion_administrativa_usuarios_por_http(client, usuario_normal, auth_headers_admin):
    # 1. Listar usuarios como admin (ruta /usuarios sin barra final)
    res_list = client.get("/usuarios", headers=auth_headers_admin)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 2

    # 2. Desactivar usuario normal (POST /usuarios/{id}/desactivar)
    res_des = client.post(
        f"/usuarios/{usuario_normal.id_usuario}/desactivar",
        headers=auth_headers_admin,
    )
    assert res_des.status_code == 200
    assert res_des.json()["activo"] is False

    # 3. Reactivar usuario normal (POST /usuarios/{id}/activar)
    res_act = client.post(
        f"/usuarios/{usuario_normal.id_usuario}/activar",
        headers=auth_headers_admin,
    )
    assert res_act.status_code == 200
    assert res_act.json()["activo"] is True
