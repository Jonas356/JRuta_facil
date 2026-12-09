from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity, get_jwt
from app.extensions import db
from app.models.seguridad import Usuario, UsuarioRol, Rol
from app.utils.security import verify_password

bp = Blueprint("auth", __name__)

@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    usuario = Usuario.query.filter_by(email=data.get("email"), activo=True).first()
    if not usuario or not verify_password(usuario.password_hash, data.get("password", "")):
        return jsonify({"error": "Credenciales inválidas"}), 401
    roles = [r.nombre for r in db.session.query(Rol).join(
        UsuarioRol, UsuarioRol.rol_id == Rol.id).filter(UsuarioRol.usuario_id == usuario.id).all()]
    claims = {"empresa_id": usuario.empresa_id, "roles": roles}
    return jsonify({
        "access_token": create_access_token(identity=str(usuario.id), additional_claims=claims),
        "refresh_token": create_refresh_token(identity=str(usuario.id), additional_claims=claims),
        "roles": roles,
    })

@bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    claims = get_jwt()
    identity = get_jwt_identity()
    return jsonify({"access_token": create_access_token(identity=identity, additional_claims={
        "empresa_id": claims.get("empresa_id"), "roles": claims.get("roles", [])
    })})

@bp.post("/empresa/contexto")
@jwt_required()
def cambiar_contexto():
    data = request.get_json(silent=True) or {}
    empresa_id = data.get("empresa_id")
    if not empresa_id:
        return jsonify({"error": "empresa_id requerido"}), 400
    claims = get_jwt()
    claims["empresa_id"] = int(empresa_id)
    token = create_access_token(identity=get_jwt_identity(), additional_claims=claims)
    return jsonify({"access_token": token, "empresa_id": int(empresa_id)})
