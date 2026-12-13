from datetime import UTC, datetime

from sqlalchemy import UniqueConstraint

from app.extensions import db


class Rol(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)


class Usuario(db.Model):
    __tablename__ = "usuarios"
    __table_args__ = (UniqueConstraint("empresa_id", "email", name="uq_usuarios_empresa_email"),)
    id = db.Column(db.Integer, primary_key=True)
    empresa_id = db.Column(db.Integer, db.ForeignKey("empresas.id"), nullable=False, index=True)
    nombre = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))


class UsuarioRol(db.Model):
    __tablename__ = "usuario_roles"
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), primary_key=True)
    rol_id = db.Column(db.Integer, db.ForeignKey("roles.id"), primary_key=True)

    usuario = db.relationship(
        "Usuario", backref=db.backref("asignaciones_rol", cascade="all, delete-orphan")
    )
    rol = db.relationship("Rol")


class Auditoria(db.Model):
    __tablename__ = "auditoria"
    id = db.Column(db.Integer, primary_key=True)
    empresa_id = db.Column(db.Integer, nullable=False, index=True)
    usuario_id = db.Column(db.Integer)
    accion = db.Column(db.String(100), nullable=False)
    entidad = db.Column(db.String(100), nullable=False)
    entidad_id = db.Column(db.Integer)
    motivo = db.Column(db.Text)
    datos = db.Column(db.JSON)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))


class TokenRevocado(db.Model):
    __tablename__ = "tokens_revocados"
    id = db.Column(db.Integer, primary_key=True)
    empresa_id = db.Column(db.Integer, db.ForeignKey("empresas.id"), nullable=False, index=True)
    jti = db.Column(db.String(36), unique=True, nullable=False, index=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    vence_at = db.Column(db.DateTime(timezone=True), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(UTC))
