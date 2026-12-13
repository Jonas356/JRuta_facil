# Auditoría técnica

## Alcance de esta iteración

Se ejecutaron las pruebas existentes, se comprobó la respuesta de OSRM local y se revisaron las rutas y servicios de asignación, estados y portal del chofer. OSRM respondió `code: Ok`. La primera ejecución de pruebas reprodujo el error `unexpected keyword argument 'days'` en el generador de alternativas.

## Hallazgos corregidos

| Área | Hallazgo | Corrección |
|---|---|---|
| Asignación RN-04 | El servicio de costos recibía `days`, pero su parámetro público es `dias`, impidiendo generar alternativas. | Se corrigió el nombre del argumento y se añadió una prueba que ejecuta el contrato Top 3. |
| Elegibilidad RN-02 | El cálculo de jornada consultaba un mapa de servicios que solo existía dentro de otra función; un chofer con servicios podía provocar `NameError`. | La carga del chofer ahora conserva juntos cada solicitud y su servicio asociado. |
| Consultas del asignador | Se consultaban documentos, servicios y solicitudes dentro de los bucles de candidatos. | Se precargan esos datos por empresa y se consultan desde mapas en memoria. Los datos de costo todavía consultan algunos valores por candidato. |
| Autorización del chofer | El portal listaba servicios de toda la empresa y las acciones no verificaban su titular. | El listado y las acciones de servicio filtran por el chofer asociado al usuario autenticado; servicio ajeno responde 404. |
| Estados | No era posible cancelar; además, la comprobación de inmutabilidad estaba duplicada. | `Cancelado` es transición válida desde Borrador, Confirmado y En Curso, exige motivo y registra historial. `Liquidado` no admite cambios, ni con `force`. |
| Documentos de chofer | Los registros duplicados de licencia podían contradecir el campo principal `licencia_vigencia`. | Ese campo es la fuente principal; documentos de licencia no se tratan como documentos adicionales. Los demás documentos sí deben cubrir la fecha de retorno. |
| Alternativas / mapa | La respuesta omitía desglose y geometría del tramo A; la justificación afirmaba un valor de penalización constante. | Se devuelve desglose, `fuente_distancia` y un `FeatureCollection` con ambos tramos. La justificación ya no fija una penalización. |
| Preparación operacional | `/health` no probaba dependencias, CORS permitía `*` por defecto y el contenedor usaba Flask de desarrollo como root. | `/health` y `/ready` verifican PostgreSQL/OSRM; CORS queda desactivado por defecto; el contenedor usa Gunicorn y usuario sin privilegios, con healthcheck. |

## Pendiente antes de considerar producción

- Implementar membresías reales usuario-empresa para el cambio de contexto; el endpoint actual no permite cambiar a otra empresa.
- Añadir limitación de intentos de login y respuestas de error uniformes.
- Agregar paginación, OpenAPI y validación Marshmallow centralizada para los recursos administrativos y de flota.
- Migrar o ampliar pruebas con PostgreSQL real para validar RLS; las pruebas actuales usan SQLite en memoria y no certifican políticas RLS.
- Reducir consultas de costos por alternativa y agregar índices compuestos requeridos para las consultas de disponibilidad.
- Agregar pruebas de seguridad RBAC/RLS, cobertura de servicios/utilidades y automatización CI.
- Construir las vistas de administración mobile-first, mapas Leaflet locales, cliente API con refresh de token, accesibilidad y flujos E2E/Lighthouse.
- Verificar compatibilidad legal de categorías de licencia y supuestos de horas de conducción con la normativa y operación real.
- Compose carga el esquema automáticamente solo al crear un volumen nuevo. El rol `rutafacil_app` todavía necesita que se le asigne la contraseña segura configurada en `.env`.
- El chequeo estático ahora pasa para `app/`; los modelos y esquemas usan extensiones dinámicas de Flask-SQLAlchemy y Marshmallow, por lo que `name-defined` se desactiva únicamente en esos módulos.

## Verificación

- `pytest`: 20 pruebas y 5 subtests pasan.
- Cobertura de `services/` y `utils/`: 85 % total.
- Ruff: `ruff check app tests` y `ruff format --check app tests` pasan.
- mypy: `mypy app` pasa para los 29 módulos analizados.
- Docker Compose valida configuración y la imagen se construye con Gunicorn.
- OSRM local respondió `code: Ok`.

No se ejecutaron pruebas E2E, Lighthouse ni integración PostgreSQL/RLS; no se consideran aprobados.
