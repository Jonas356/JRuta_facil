from functools import wraps

from flask import g, jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.extensions import db
from app.models.seguridad import Rol, Usuario, UsuarioRol
from app.utils.tenant import set_tenant_context


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            try:
                empresa_id = set_tenant_context(claims.get("empresa_id"))
                identity = get_jwt_identity()
                if identity is None:
                    raise ValueError("Identidad ausente")
                usuario_id = int(identity)
            except (TypeError, ValueError):
                return jsonify({"error": "Token sin contexto de empresa válido"}), 401

            usuario = Usuario.query.filter_by(
                id=usuario_id,
                empresa_id=empresa_id,
                activo=True,
            ).first()
            if usuario is None:
                return jsonify({"error": "Usuario inactivo o fuera de su empresa"}), 401

            role_names = {
                row.nombre
                for row in db.session.query(Rol.nombre)
                .join(UsuarioRol, UsuarioRol.rol_id == Rol.id)
                .filter(UsuarioRol.usuario_id == usuario_id)
                .all()
            }
            if not role_names.intersection(roles):
                return jsonify({"error": "Permisos insuficientes"}), 403

            g.usuario_id = usuario_id
            return fn(*args, **kwargs)

        return wrapper

    return decorator
