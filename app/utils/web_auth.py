from functools import wraps

from flask import abort, g, redirect, request, url_for
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from app.extensions import db
from app.models.seguridad import Rol, Usuario, UsuarioRol


def page_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            verify_jwt_in_request(optional=True)
            claims = get_jwt()
            identity = get_jwt_identity()
            if identity is None or claims.get("empresa_id") is None:
                next_url = request.full_path if request.query_string else request.path
                return redirect(url_for("auth_pages.login_page", next=next_url))

            try:
                user_id = int(identity)
                company_id = int(claims["empresa_id"])
            except (KeyError, TypeError, ValueError):
                return redirect(url_for("auth_pages.login_page"))

            user = Usuario.query.filter_by(
                id=user_id,
                empresa_id=company_id,
                activo=True,
            ).first()
            if user is None:
                return redirect(url_for("auth_pages.login_page"))

            roles = [
                row.nombre
                for row in db.session.query(Rol.nombre)
                .join(UsuarioRol, UsuarioRol.rol_id == Rol.id)
                .filter(UsuarioRol.usuario_id == user_id)
                .order_by(Rol.nombre)
                .all()
            ]
            if allowed_roles and not set(roles).intersection(allowed_roles):
                abort(403)

            g.web_user = user
            g.web_roles = roles
            g.web_company_id = company_id
            g.web_csrf_token = request.cookies.get("csrf_access_token", "")
            return view(*args, **kwargs)

        return wrapped

    return decorator
