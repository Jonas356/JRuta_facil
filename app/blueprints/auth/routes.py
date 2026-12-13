from datetime import UTC, datetime
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_jwt_extended import (
    get_jwt,
    get_jwt_identity,
    jwt_required,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
    verify_jwt_in_request,
)

from app.extensions import db
from app.models.seguridad import Rol, TokenRevocado, Usuario, UsuarioRol
from app.utils.security import issue_access_token, issue_token_pair, verify_password
from app.utils.tenant import set_tenant_context
from app.utils.web_auth import page_required

bp = Blueprint("auth", __name__)
pages_bp = Blueprint("auth_pages", __name__, template_folder="templates")


def _role_names(usuario_id: int) -> list[str]:
    return [
        row.nombre
        for row in db.session.query(Rol.nombre)
        .join(UsuarioRol, UsuarioRol.rol_id == Rol.id)
        .filter(UsuarioRol.usuario_id == usuario_id)
        .order_by(Rol.nombre)
        .all()
    ]


def _authenticate(data):
    if (
        not data.get("empresa_id")
        or not isinstance(data.get("email"), str)
        or not data["email"].strip()
        or not isinstance(data.get("password"), str)
        or not data["password"]
    ):
        return None, {"error": "Completa el código de empresa, correo y contraseña."}, 400
    try:
        empresa_id = set_tenant_context(data["empresa_id"])
    except ValueError:
        return None, {"error": "Credenciales inválidas."}, 401

    usuario = Usuario.query.filter_by(
        empresa_id=empresa_id,
        email=data["email"].strip().lower(),
        activo=True,
    ).first()
    if usuario is None or not verify_password(usuario.password_hash, data["password"]):
        return None, {"error": "Credenciales inválidas."}, 401

    roles = _role_names(usuario.id)
    tokens = issue_token_pair(usuario.id, empresa_id, roles)
    db.session.commit()
    return {"usuario": usuario, "roles": roles, "tokens": tokens}, None, 200


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    authenticated, error, status = _authenticate(data)
    if error is not None:
        return jsonify(error), status
    response = jsonify({**authenticated["tokens"], "roles": authenticated["roles"]})
    set_access_cookies(response, authenticated["tokens"]["access_token"])
    set_refresh_cookies(response, authenticated["tokens"]["refresh_token"])
    return response


@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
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
    access_token = issue_access_token(
        usuario.id,
        empresa_id,
        _role_names(usuario.id),
    )
    response = jsonify({"access_token": access_token})
    set_access_cookies(response, access_token)
    return response


@bp.post("/logout")
@jwt_required()
def logout():
    token = get_jwt()
    try:
        usuario_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return jsonify({"error": "Identidad inválida"}), 401
    db.session.add(
        TokenRevocado(
            empresa_id=get_jwt()["empresa_id"],
            jti=token["jti"],
            usuario_id=usuario_id,
            vence_at=datetime.fromtimestamp(token["exp"], UTC),
        )
    )
    db.session.commit()
    response = jsonify({"mensaje": "Sesión cerrada"})
    unset_jwt_cookies(response)
    return response


@bp.post("/logout/refresh")
@jwt_required(refresh=True)
def logout_refresh():
    token = get_jwt()
    try:
        usuario_id = int(get_jwt_identity())
        empresa_id = int(token["empresa_id"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Token sin contexto de empresa válido"}), 401
    db.session.add(
        TokenRevocado(
            empresa_id=empresa_id,
            jti=token["jti"],
            usuario_id=usuario_id,
            vence_at=datetime.fromtimestamp(token["exp"], UTC),
        )
    )
    db.session.commit()
    response = jsonify({"mensaje": "Sesión cerrada"})
    unset_jwt_cookies(response)
    return response


@bp.post("/empresa/contexto")
@jwt_required()
def cambiar_contexto():
    claims = get_jwt()
    try:
        current_empresa_id = set_tenant_context(claims.get("empresa_id"))
        raw_requested_empresa_id = (request.get_json(silent=True) or {}).get("empresa_id")
        if raw_requested_empresa_id is None:
            raise ValueError("empresa_id ausente")
        requested_empresa_id = int(raw_requested_empresa_id)
        identity = get_jwt_identity()
        if identity is None:
            raise ValueError("Identidad ausente")
        usuario_id = int(identity)
    except (TypeError, ValueError):
        return jsonify({"error": "empresa_id válido requerido"}), 400
    if requested_empresa_id != current_empresa_id:
        return jsonify(
            {"error": "El usuario no tiene una membresía registrada en esa empresa"}
        ), 403
    usuario = Usuario.query.filter_by(
        id=usuario_id,
        empresa_id=requested_empresa_id,
        activo=True,
    ).first()
    if usuario is None:
        return jsonify({"error": "Usuario no pertenece a la empresa solicitada"}), 403
    return jsonify(
        {
            **issue_token_pair(
                usuario.id,
                requested_empresa_id,
                _role_names(usuario.id),
            ),
            "empresa_id": requested_empresa_id,
        }
    )


@pages_bp.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "GET":
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        claims = get_jwt()
        if identity is not None and claims.get("empresa_id") is not None:
            if "Administrador" in claims.get("roles", []):
                return redirect(url_for("admin_pages.dashboard"))
            if "Operador" in claims.get("roles", []):
                return redirect(url_for("flota_pages.vehiculos_page"))
            if "Chofer" in claims.get("roles", []):
                return redirect(url_for("static", filename="index.html"))
            return render_template("auth/login.html")
        return render_template("auth/login.html")

    data = {
        "empresa_id": request.form.get("empresa_id", ""),
        "email": request.form.get("email", ""),
        "password": request.form.get("password", ""),
    }
    authenticated, error, status = _authenticate(data)
    if error is not None:
        flash(error["error"], "danger")
        return render_template("auth/login.html"), status

    next_url = request.form.get("next", "")
    parsed_next = urlsplit(next_url)
    if (
        not next_url.startswith("/")
        or next_url.startswith("//")
        or "\\" in next_url
        or parsed_next.netloc
        or parsed_next.scheme
    ):
        next_url = ""
    if not next_url:
        if "Administrador" in authenticated["roles"]:
            next_url = url_for("admin_pages.dashboard")
        elif "Operador" in authenticated["roles"]:
            next_url = url_for("flota_pages.vehiculos_page")
        elif "Chofer" in authenticated["roles"]:
            next_url = url_for("static", filename="index.html")
        else:
            next_url = url_for("auth_pages.login_page")
    response = make_response(redirect(next_url))
    set_access_cookies(response, authenticated["tokens"]["access_token"])
    set_refresh_cookies(response, authenticated["tokens"]["refresh_token"])
    return response


@pages_bp.post("/logout")
@page_required()
def logout_page():
    token = get_jwt()
    identity = get_jwt_identity()
    try:
        usuario_id = int(identity)
        empresa_id = int(token["empresa_id"])
    except (KeyError, TypeError, ValueError):
        flash("No se pudo validar la sesión para cerrarla.", "danger")
        return redirect(url_for("auth_pages.login_page"))

    db.session.add(
        TokenRevocado(
            empresa_id=empresa_id,
            jti=token["jti"],
            usuario_id=usuario_id,
            vence_at=datetime.fromtimestamp(token["exp"], UTC),
        )
    )
    db.session.commit()
    response = make_response(redirect(url_for("auth_pages.login_page")))
    unset_jwt_cookies(response)
    flash("Sesión cerrada correctamente.", "success")
    return response
