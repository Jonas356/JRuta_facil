# RutaFácil

MVP de gestión de transporte turístico construido con Flask, SQLAlchemy, PostgreSQL y una PWA para conductores. Integra OSRM para calcular rutas por carretera.

## Requisitos

- Python 3.12
- Docker Desktop y Docker Compose (recomendado para PostgreSQL)
- Un servidor OSRM con datos de Bolivia accesible en el puerto `5001`

## Ejecutar con Docker

Desde esta carpeta:

```powershell
docker compose up -d db
```

En un volumen PostgreSQL nuevo, Compose carga `schema.sql` automáticamente al inicializar la base. Los scripts de inicialización no vuelven a ejecutarse sobre volúmenes existentes; para actualizar una base existente, aplica `schema.sql` manualmente como propietario:

```powershell
docker compose cp .\schema.sql db:/tmp/schema.sql
docker compose exec db psql -U rutafacil -d rutafacil -f /tmp/schema.sql
```

La base de datos queda disponible en `localhost:5432` y Flask en `http://localhost:5000`.

El esquema crea el rol de ejecución `rutafacil_app`, que no es propietario, superusuario ni tiene `BYPASSRLS`. Flask debe conectarse con ese rol, no con el propietario `rutafacil`, para que PostgreSQL aplique RLS. El rol se crea sin contraseña. Asígnale una antes de iniciar la app:

```powershell
docker compose exec db psql -U rutafacil -d postgres
```

En `psql`, ejecuta `\password rutafacil_app`, escribe una contraseña y sal con `\q`. Configura esa misma clave en `APP_DB_PASSWORD` y `DATABASE_URL` de `.env`. No publiques ni compartas esa clave.

Después inicia Flask dentro de Docker:

```powershell
docker compose up --build app
```

El contenedor ejecuta Gunicorn con un usuario sin privilegios. En Docker, OSRM apunta por defecto a `http://host.docker.internal:5001`, es decir, a OSRM ejecutándose en la máquina anfitriona. Para cambiarlo, define `DOCKER_OSRM_URL` en `.env`.

Los valores de respaldo de Compose son solo para desarrollo local; define secretos únicos mediante `.env` antes de compartir el entorno o desplegarlo.

## Ejecutar Flask localmente en Windows

Inicia PostgreSQL y aplica el esquema como se indicó arriba. Después, desde esta carpeta:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Si ya tienes un entorno virtual en la carpeta padre, como en el entorno de desarrollo actual, puedes activarlo en su lugar:

```powershell
..\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

En ese caso no ejecutes `py -3.12 -m venv .venv`; usa el entorno virtual existente.

Edita `.env` y reemplaza los valores de ejemplo de `DATABASE_URL`, `APP_DB_PASSWORD`, `SECRET_KEY` y `JWT_SECRET_KEY`; configura también `OSRM_URL`. `Copy-Item .env.example .env` solo es necesario si aún no tienes `.env`, para no sobrescribir tu configuración. Para Flask ejecutándose directamente en Windows, la URL OSRM local habitual es `http://127.0.0.1:5001`.

Arranca la aplicación:

```powershell
python run.py
```

Abre `http://127.0.0.1:5000/` para iniciar sesión; al autenticarte, se abrirá el módulo correspondiente a tu rol. La PWA del chofer continúa en `http://127.0.0.1:5000/static/index.html`. Usa `/health` para comprobar el estado de Flask y sus dependencias.

## Interfaz web administrativa

La interfaz server-rendered está disponible en:

- `http://127.0.0.1:5000/login`: inicio de sesión con código de empresa.
- `http://127.0.0.1:5000/admin`: resumen, solo para el rol Administrador.
- `http://127.0.0.1:5000/admin/usuarios` y `/admin/configuracion`: usuarios, parámetros y base de agencia.
- `http://127.0.0.1:5000/flota/vehiculos`, `/flota/choferes` y `/flota/documentos`: gestión de flota y alertas.
- `/` redirige al inicio de sesión. La PWA del chofer permanece disponible en `/static/index.html`; se eliminó el menú temporal `/prueba`.

La sesión web usa JWT en cookies `HttpOnly` y protección CSRF. Las APIs JSON siguen aceptando `Authorization: Bearer`. Ingresa el ID de empresa que te proporcione el administrador; no existe un listado público de empresas.

Bootstrap 5.3.9 y las fuentes Inter/JetBrains Mono 5.3.1 están autoalojados en `app/static/vendor/`, por lo que npm no es necesario para ejecutar la aplicación. `package.json` y `package-lock.json` fijan las versiones para actualizar esos recursos de forma reproducible. Las pantallas de administración usan JavaScript para las operaciones API; el login funciona también como formulario HTML tradicional.

## Comprobaciones

Instala las herramientas de desarrollo y ejecuta la suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m pytest --cov=app.services --cov=app.utils --cov-report=term-missing
python -m ruff check app tests
python -m ruff format --check app tests
python -m mypy app
```

Desde la carpeta del proyecto y con el entorno virtual activado, prueba la conexión de Flask a PostgreSQL:

```powershell
python -c "from app import create_app; from app.extensions import db; from sqlalchemy import text; app=create_app(); ctx=app.app_context(); ctx.push(); print(db.session.execute(text('SELECT 1')).scalar()); ctx.pop()"
```

El resultado esperado es `1`.

Prueba OSRM desde la máquina donde se ejecuta Flask:

```powershell
$r = Invoke-RestMethod "http://127.0.0.1:5001/route/v1/driving/-68.1193,-16.5000;-68.15,-16.49?overview=false" -TimeoutSec 5
$r.code
```

El resultado esperado es `Ok`. Las coordenadas se envían en orden longitud,latitud. Las rutas `/health` y `/ready` comprueban PostgreSQL y OSRM; responden `ok` si ambos están disponibles o `degraded` con HTTP 503 si alguno falla.

## API

Los endpoints están agrupados por blueprint:

| Prefijo            | Área                                                           |
| ------------------ | -------------------------------------------------------------- |
| `/api/auth`        | Inicio de sesión, refresh y contexto de empresa                |
| `/api/admin`       | Usuarios, paquetes y parámetros                                |
| `/api/flota`       | Vehículos, choferes y documentación                            |
| `/api/operaciones` | Solicitudes, alternativas, asignación, estados y liquidaciones |
| `/api/chofer`      | Servicios, gastos y sincronización                             |
| `/api/reportes`    | Costos, utilización y desviaciones                             |

La mayoría de estos endpoints requiere un token JWT y roles configurados.

## Esquema y datos iniciales

`schema.sql` crea las tablas, políticas RLS, triggers, roles y permisos necesarios. Puede volver a ejecutarse para aplicar los cambios aditivos de columnas y políticas. Ejecútalo como el propietario de la base, no como `rutafacil_app`. Flask-Migrate está configurado, pero el esquema inicial se mantiene en ese archivo; no ejecutes `flask db upgrade` hasta que el repositorio tenga migraciones iniciales acordadas.

El esquema inserta los roles de sistema, pero no crea una empresa ni un administrador. Para crear ambos de forma interactiva y establecer la base geográfica:

```powershell
flask --app run.py create-admin
```

El comando solicita nombre de empresa, coordenadas de la agencia, nombre y correo del administrador; solicita la contraseña sin mostrarla. Después inicia sesión con `empresa_id` y las credenciales creadas. No hay credenciales de administrador predeterminadas.

El login se realiza con `POST /api/auth/login` y JSON con `empresa_id`, `email` y `password`.

## Estado y seguridad

Este repositorio es una base para desarrollo e integración, no una instalación lista para producción. Antes de usar datos reales, revisa las reglas locales de compatibilidad de licencia, el proceso de creación inicial de cuentas, los secretos, CORS y la configuración de despliegue. No publiques `.env` ni contraseñas.

La compatibilidad provisional de licencias usa límites de capacidad configurados en el motor (`A`: hasta 7 pasajeros, `B`: hasta 20, `C`: hasta 1000); ajústalos a las categorías legales aplicables antes de asignar servicios reales. Si OSRM no entrega duración, el motor estima el tiempo con `velocidad_promedio_kmh` (40 km/h por defecto). La conducción estimada se distribuye entre las fechas de servicio porque el modelo no registra un itinerario diario; valida esa aproximación antes de usarla como control operativo definitivo.
