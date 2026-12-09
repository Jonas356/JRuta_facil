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
docker compose cp .\schema.sql db:/tmp/schema.sql
docker compose exec db psql -U rutafacil -d rutafacil -f /tmp/schema.sql
docker compose up --build app
```

La base de datos queda disponible en `localhost:5432` y Flask en `http://localhost:5000`. El esquema SQL se debe aplicar una vez a una base nueva antes de usar los endpoints que consultan tablas. El archivo Compose no carga `schema.sql` automáticamente.

En Docker, la configuración de OSRM de Compose apunta a `http://host.docker.internal:5001`, es decir, a OSRM ejecutándose en la máquina anfitriona. Si OSRM está en otro host o contenedor, ajusta `OSRM_URL` para que Flask pueda alcanzarlo.

Las credenciales incluidas en `docker-compose.yml` son solo para desarrollo local; cámbialas antes de cualquier despliegue.

## Ejecutar Flask localmente en Windows

Inicia PostgreSQL y aplica el esquema como se indicó arriba. Después, desde esta carpeta:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si ya tienes un entorno virtual en la carpeta padre, como en el entorno de desarrollo actual, puedes activarlo en su lugar:

```powershell
..\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

En ese caso no ejecutes `py -3.12 -m venv .venv`; usa el entorno virtual existente.

Edita `.env` y configura `DATABASE_URL`, `SECRET_KEY`, `JWT_SECRET_KEY` y `OSRM_URL`. Para Flask ejecutándose directamente en Windows, la URL OSRM local habitual es `http://127.0.0.1:5001`.

Arranca la aplicación:

```powershell
python run.py
```

Abre `http://127.0.0.1:5000/` para la PWA y `http://127.0.0.1:5000/health` para comprobar que Flask responde.

## Comprobaciones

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

El resultado esperado es `Ok`. Las coordenadas se envían en orden longitud,latitud. La ruta `/health` solo informa la URL OSRM configurada; no comprueba la conexión a OSRM ni a PostgreSQL.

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

`schema.sql` crea las tablas, políticas RLS y triggers. Flask-Migrate está configurado, pero el esquema inicial se mantiene en ese archivo; no ejecutes `flask db upgrade` hasta que el repositorio tenga migraciones iniciales acordadas.

El esquema no crea una empresa, usuarios ni asignaciones de roles. Deben crearse antes de poder iniciar sesión. No hay credenciales de administrador predeterminadas.

## Estado y seguridad

Este repositorio es una base para desarrollo e integración, no una instalación lista para producción. Antes de usar datos reales, revisa el aislamiento multiempresa y las políticas RLS, la creación inicial de cuentas, los secretos, CORS y la configuración de despliegue. No publiques `.env` ni contraseñas.
