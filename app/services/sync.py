from app.extensions import db
from app.models.sync import EventoSync


def procesar_evento(empresa_id, idempotency_key, tipo, payload):
    existing = EventoSync.query.filter_by(idempotency_key=idempotency_key).first()
    if existing:
        return existing, True
    evento = EventoSync(
        empresa_id=empresa_id,
        idempotency_key=idempotency_key,
        tipo=tipo,
        payload=payload,
    )
    db.session.add(evento)
    db.session.flush()
    evento.procesado = True
    return evento, False
