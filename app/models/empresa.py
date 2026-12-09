from datetime import datetime, timezone
from app.extensions import db

class Empresa(db.Model):
    __tablename__ = "empresas"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    nit = db.Column(db.String(30), unique=True)
    direccion_base_agencia = db.Column(db.String(250))
    base_latitud = db.Column(db.Numeric(10, 7))
    base_longitud = db.Column(db.Numeric(10, 7))
    activo = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
