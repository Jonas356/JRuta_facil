from flask import g, has_app_context, request
from flask_jwt_extended import get_jwt, verify_jwt_in_request
from sqlalchemy import event, text

from app.extensions import db


def _restore_context_after_transaction_begin(session, transaction, connection):
    if not has_app_context():
        return
    empresa_id = getattr(g, "empresa_id", None)
    if empresa_id is not None and connection.dialect.name == "postgresql":
        connection.execute(
            text("SELECT set_config('app.empresa_id', :empresa_id, true)"),
            {"empresa_id": str(_tenant_id(empresa_id))},
        )


def _tenant_id(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError("empresa_id debe ser un entero positivo")
    if not isinstance(value, (int, str)):
        raise ValueError("empresa_id debe ser un entero positivo")
    try:
        empresa_id = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("empresa_id debe ser un entero positivo") from exc
    if empresa_id <= 0:
        raise ValueError("empresa_id debe ser un entero positivo")
    return empresa_id


def set_tenant_context(empresa_id: object) -> int:
    tenant_id = _tenant_id(empresa_id)
    g.empresa_id = tenant_id
    if db.session.get_bind().dialect.name == "postgresql":
        db.session.execute(
            text("SELECT set_config('app.empresa_id', :empresa_id, true)"),
            {"empresa_id": str(tenant_id)},
        )
    return tenant_id


def get_current_empresa_id() -> int:
    tenant_id = getattr(g, "empresa_id", None)
    if tenant_id is None:
        raise RuntimeError("No hay contexto de empresa activo")
    tenant_id = _tenant_id(tenant_id)
    if db.session.get_bind().dialect.name == "postgresql":
        current_id = db.session.execute(
            text("SELECT NULLIF(current_setting('app.empresa_id', true), '')::integer")
        ).scalar_one_or_none()
        if current_id != tenant_id:
            raise RuntimeError("El contexto de empresa PostgreSQL no coincide con la petición")
    return tenant_id


def tenant_middleware(app):
    session_factory = db.session.session_factory
    if not event.contains(session_factory, "after_begin", _restore_context_after_transaction_begin):
        event.listen(session_factory, "after_begin", _restore_context_after_transaction_begin)

    @app.before_request
    def establish_authenticated_tenant():
        if request.method == "POST" and request.endpoint in {
            "auth.login",
            "auth_pages.login_page",
        }:
            return
        verify_jwt_in_request(
            optional=True,
            refresh=request.endpoint in {"auth.refresh", "auth.logout_refresh"},
        )
        claims = get_jwt()
        empresa_id = claims.get("empresa_id")
        if empresa_id is not None:
            set_tenant_context(empresa_id)
