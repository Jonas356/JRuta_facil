from flask import request, g
from flask_jwt_extended import get_jwt
from sqlalchemy import text

def set_tenant_context(db, empresa_id=None):
    if empresa_id is not None:
        g.empresa_id = int(empresa_id)
        db.session.execute(text("SELECT set_config('app.empresa_id', :empresa_id, true)"), {"empresa_id": str(empresa_id)})

def tenant_middleware(app, db):
    @app.before_request
    def load_tenant():
        empresa_id = request.headers.get("X-Empresa-ID")
        if not empresa_id:
            try:
                claims = get_jwt()
                empresa_id = claims.get("empresa_id")
            except Exception:
                empresa_id = None
        if empresa_id:
            set_tenant_context(db, empresa_id)
