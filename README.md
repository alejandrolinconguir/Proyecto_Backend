:::writing{variant="document" id="63821"}
### 1. Configurar variables de entorno

Crea un archivo `.env` en la raíz del proyecto tomando como base la plantilla `.env.example`.

En PowerShell:

```powershell
Copy-Item .env.example .env
```

En Linux o macOS:

```bash
cp .env.example .env
```

Edita el archivo `.env` y configura las variables necesarias para la conexión a PostgreSQL:

- `POSTGRES_DB`: nombre de la base de datos.
- `POSTGRES_USER`: usuario de PostgreSQL.
- `POSTGRES_PASSWORD`: contraseña de PostgreSQL.
- `POSTGRES_HOST`: dirección del servidor de base de datos.
- `POSTGRES_PORT`: puerto de conexión.

**Importante:** el archivo `.env` contiene información privada y no debe subirse al repositorio. Utiliza `.env.example` como plantilla para compartir la configuración sin publicar contraseñas reales.

### 2. Iniciar el proyecto con Docker Compose

Asegúrate de tener Docker Desktop abierto y funcionando. Desde la carpeta raíz del proyecto, ejecuta:

```bash
docker compose up -d --build
```

Este comando construye la imagen de la API e inicia los servicios definidos en `compose.yaml`:

| Servicio | Función |
|---|---|
| `api` | Ejecuta la API desarrollada con FastAPI. |
| `postgres` | Proporciona la base de datos PostgreSQL. |
| `adminer` | Permite administrar visualmente la base de datos. |

PostgreSQL utiliza un volumen persistente llamado `retrogames_data`, para conservar la información aunque los contenedores se detengan o se vuelvan a crear.

### 3. Comprobar el estado de los servicios

Para comprobar que los contenedores estén ejecutándose:

```bash
docker compose ps
```

PostgreSQL debe aparecer como `healthy` antes de que la API pueda iniciar, debido a la dependencia configurada en Docker Compose.

### 4. Acceder a la aplicación

Una vez iniciados los servicios, se puede acceder a través de las siguientes direcciones:

| Recurso | Dirección |
|---|---|
| API | http://localhost:8000 |
| Documentación Swagger | http://localhost:8000/docs |
| Documentación alternativa | http://localhost:8000/redoc |
| Adminer | http://localhost:8081 |

Para ingresar a Adminer, utiliza los datos configurados en `.env`. Como servidor de base de datos, utiliza `postgres`, que es el nombre del servicio dentro de la red de Docker Compose.

### 5. Conexión a PostgreSQL

La configuración de conexión depende del entorno desde el que se accede:

| Entorno | Servidor | Puerto |
|---|---|---|
| Desde el equipo local | `127.0.0.1` | `5433` |
| Desde los contenedores Docker | `postgres` | `5432` |

Docker Compose configura automáticamente la conexión interna de la API hacia el servicio `postgres`.

### 6. Ejecutar migraciones de la base de datos

Para aplicar las migraciones pendientes de Alembic dentro del contenedor de la API:

```bash
docker compose exec api alembic upgrade head
```

Este comando actualiza el esquema de la base de datos hasta la última migración disponible.

### 7. Consultar los registros de ejecución

Para revisar los registros de todos los servicios:

```bash
docker compose logs -f
```

Para consultar únicamente los registros de la API:

```bash
docker compose logs -f api
```

Para PostgreSQL:

```bash
docker compose logs -f postgres
```

### 8. Detener los servicios

Para detener los contenedores sin eliminar los datos persistentes:

```bash
docker compose stop
```

Para iniciarlos nuevamente:

```bash
docker compose up -d
```

### 9. Reconstruir la API

Cuando se realicen cambios en el código de la aplicación o en sus dependencias, se puede reconstruir y levantar nuevamente el servicio de la API mediante:

```bash
docker compose up -d --build api
```

Este comando vuelve a construir la imagen de la API y aplica los cambios, manteniendo la base de datos y su volumen persistente.
:::