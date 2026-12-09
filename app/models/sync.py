from datetime import datetime, timezone
from app.extensions import db

class EventoSync(db.Model):
    __tablename__ = "eventos_sync"
    id = db.Column(db.Integer, primary_key=True)
    empresa_id = db.Column(db.Integer, nullable=False, index=True)
    idempotency_key = db.Column(db.String(100), nullable=False, unique=True)
    tipo = db.Column(db.String(50), nullable=False)
    payload = db.Column(db.JSON, nullable=False)
    procesado = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
