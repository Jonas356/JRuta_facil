from datetime import date
from flask import Blueprint, request, jsonify, g
from app.extensions import db
from app.models.flota import Vehiculo, Chofer, DocumentacionVehiculo, DocumentacionChofer
from app.utils.decorators import roles_required

bp = Blueprint("flota", __name__)

@bp.get("/vehiculos")
@roles_required("Administrador", "Operador")
def listar_vehiculos():
    return jsonify([{"id": v.id, "placa": v.placa, "tipo": v.tipo, "capacidad": v.capacidad,
                     "operativo": v.operativo} for v in Vehiculo.query.filter_by(empresa_id=g.empresa_id).all()])

@bp.post("/vehiculos")
@roles_required("Administrador")
def crear_vehiculo():
    data = request.get_json(silent=True) or {}
    required = ("placa", "tipo", "capacidad", "rendimiento_km_l")
    if not all(k in data for k in required):
        return jsonify({"error": "Datos de vehículo incompletos"}), 400
    vehiculo = Vehiculo(empresa_id=g.empresa_id, placa=data["placa"], tipo=data["tipo"],
                        capacidad=data["capacidad"], rendimiento_km_l=data["rendimiento_km_l"],
                        operativo=data.get("operativo", True),
                        base_latitud=data.get("base_latitud"), base_longitud=data.get("base_longitud"))
    db.session.add(vehiculo)
    db.session.commit()
    return jsonify({"id": vehiculo.id}), 201

@bp.get("/choferes")
@roles_required("Administrador", "Operador")
def listar_choferes():
    return jsonify([{"id": c.id, "nombre": c.nombre, "licencia_categoria": c.licencia_categoria,
                     "activo": c.activo} for c in Chofer.query.filter_by(empresa_id=g.empresa_id).all()])

@bp.post("/choferes")
@roles_required("Administrador")
def crear_chofer():
    data = request.get_json(silent=True) or {}
    if not all(k in data for k in ("nombre", "licencia_categoria", "licencia_vigencia")):
        return jsonify({"error": "Datos de chofer incompletos"}), 400
    chofer = Chofer(empresa_id=g.empresa_id, nombre=data["nombre"],
                    licencia_categoria=data["licencia_categoria"],
                    licencia_vigencia=date.fromisoformat(data["licencia_vigencia"]),
                    usuario_id=data.get("usuario_id"), activo=data.get("activo", True))
    db.session.add(chofer)
    db.session.commit()
    return jsonify({"id": chofer.id}), 201

@bp.post("/vehiculos/<int:vehiculo_id>/documentacion")
@roles_required("Administrador")
def documentacion_vehiculo(vehiculo_id):
    data = request.get_json(silent=True) or {}
    doc = DocumentacionVehiculo(empresa_id=g.empresa_id, vehiculo_id=vehiculo_id,
                                tipo=data["tipo"], vence=date.fromisoformat(data["vence"]))
    db.session.add(doc)
    db.session.commit()
    return jsonify({"id": doc.id}), 201

@bp.post("/choferes/<int:chofer_id>/documentacion")
@roles_required("Administrador")
def documentacion_chofer(chofer_id):
    data = request.get_json(silent=True) or {}
    doc = DocumentacionChofer(empresa_id=g.empresa_id, chofer_id=chofer_id,
                              tipo=data["tipo"], vence=date.fromisoformat(data["vence"]))
    db.session.add(doc)
    db.session.commit()
    return jsonify({"id": doc.id}), 201
