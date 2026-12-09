from flask import Blueprint, request, jsonify, g
from marshmallow import ValidationError
from app.extensions import db
from app.models.operacion import Servicio
from app.models.costos import GastoRuta
from app.schemas.gasto import GastoSchema, SyncSchema
from app.services.estado import cambiar_estado
from app.services.sync import procesar_evento
from app.utils.decorators import roles_required

bp = Blueprint("chofer", __name__)

@bp.get("/servicios")
@roles_required("Chofer")
def mis_servicios():
    return jsonify([{"id": s.id, "estado": s.estado, "solicitud_id": s.solicitud_id}
                    for s in Servicio.query.filter_by(empresa_id=g.empresa_id).all()])

@bp.post("/servicios/<int:servicio_id>/iniciar")
@roles_required("Chofer")
def iniciar(servicio_id):
    servicio = Servicio.query.filter_by(id=servicio_id, empresa_id=g.empresa_id).first_or_404()
    try:
        cambiar_estado(servicio, "En Curso")
        db.session.commit()
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 422
    return jsonify({"id": servicio.id, "estado": servicio.estado})

@bp.post("/servicios/<int:servicio_id>/finalizar")
@roles_required("Chofer")
def finalizar(servicio_id):
    servicio = Servicio.query.filter_by(id=servicio_id, empresa_id=g.empresa_id).first_or_404()
    try:
        cambiar_estado(servicio, "Finalizado")
        db.session.commit()
    except ValueError as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 422
    return jsonify({"id": servicio.id, "estado": servicio.estado})

@bp.post("/servicios/<int:servicio_id>/gastos")
@roles_required("Chofer")
def gasto(servicio_id):
    try:
        data = GastoSchema().load(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": exc.messages}), 400
    if data["monto"] > 50 and not data["fotografia_url"]:
        return jsonify({"error": "Fotografía obligatoria para gastos mayores a Bs 50.00"}), 400
    servicio = Servicio.query.filter_by(id=servicio_id, empresa_id=g.empresa_id).first_or_404()
    existing = GastoRuta.query.filter_by(idempotency_key=data["idempotency_key"]).first()
    if existing:
        return jsonify({"id": existing.id, "duplicado": True})
    gasto = GastoRuta(
        empresa_id=g.empresa_id, servicio_id=servicio.id, tipo=data["tipo"],
        monto=data["monto"], fotografia_url=data["fotografia_url"],
        idempotency_key=data["idempotency_key"], sincronizado=True,
    )
    db.session.add(gasto)
    db.session.commit()
    return jsonify({"id": gasto.id, "duplicado": False}), 201

@bp.post("/sync")
@roles_required("Chofer")
def sync():
    try:
        data = SyncSchema().load(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": exc.messages}), 400
    evento, duplicado = procesar_evento(g.empresa_id, data["idempotency_key"], data["tipo"], data["payload"])
    db.session.commit()
    return jsonify({"id": evento.id, "procesado": evento.procesado, "duplicado": duplicado})
