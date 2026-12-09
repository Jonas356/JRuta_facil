from flask import Blueprint, request, jsonify
from flask import g
from marshmallow import ValidationError
from app.extensions import db
from app.models.seguridad import Usuario
from app.models.operacion import PaqueteTuristico
from app.models.costos import ParametroSistema
from app.utils.decorators import roles_required
from app.utils.security import hash_password

bp = Blueprint("admin", __name__)

@bp.get("/usuarios")
@roles_required("Administrador")
def usuarios():
    return jsonify([{"id": u.id, "nombre": u.nombre, "email": u.email, "activo": u.activo}
                    for u in Usuario.query.filter_by(empresa_id=g.empresa_id).all()])

@bp.post("/usuarios")
@roles_required("Administrador")
def crear_usuario():
    data = request.get_json(silent=True) or {}
    if not all(data.get(k) for k in ("nombre", "email", "password")):
        return jsonify({"error": "nombre, email y password son requeridos"}), 400
    if Usuario.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "El correo ya existe"}), 409
    usuario = Usuario(empresa_id=g.empresa_id, nombre=data["nombre"], email=data["email"],
                      password_hash=hash_password(data["password"]))
    db.session.add(usuario)
    db.session.commit()
    return jsonify({"id": usuario.id}), 201

@bp.post("/paquetes")
@roles_required("Administrador")
def crear_paquete():
    data = request.get_json(silent=True) or {}
    required = ("nombre", "destino_latitud", "destino_longitud")
    if not all(k in data for k in required):
        return jsonify({"error": "Datos de paquete incompletos"}), 400
    paquete = PaqueteTuristico(
        empresa_id=g.empresa_id, nombre=data["nombre"],
        destino_latitud=data["destino_latitud"], destino_longitud=data["destino_longitud"],
        distancia_estimada_km=data.get("distancia_estimada_km", 0),
        viatico_diario=data.get("viatico_diario", 0), dias=data.get("dias", 1),
    )
    db.session.add(paquete)
    db.session.commit()
    return jsonify({"id": paquete.id}), 201

@bp.get("/paquetes")
@roles_required("Administrador", "Operador")
def listar_paquetes():
    return jsonify([{"id": p.id, "nombre": p.nombre, "distancia_estimada_km": float(p.distancia_estimada_km),
                     "destino_latitud": float(p.destino_latitud), "destino_longitud": float(p.destino_longitud)}
                    for p in PaqueteTuristico.query.filter_by(empresa_id=g.empresa_id, activo=True).all()])

@bp.post("/parametros")
@roles_required("Administrador")
def parametros():
    data = request.get_json(silent=True) or {}
    if not data.get("clave") or "valor" not in data:
        return jsonify({"error": "clave y valor son requeridos"}), 400
    parametro = ParametroSistema.query.filter_by(empresa_id=g.empresa_id, clave=data["clave"]).first()
    if parametro:
        parametro.valor = data["valor"]
    else:
        parametro = ParametroSistema(empresa_id=g.empresa_id, clave=data["clave"], valor=data["valor"])
        db.session.add(parametro)
    db.session.commit()
    return jsonify({"id": parametro.id, "clave": parametro.clave, "valor": float(parametro.valor)})
