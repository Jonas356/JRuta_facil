from flask import g

from app.extensions import db
from app.models.operacion import HistorialEstadoServicio

TRANSITIONS = {
    "Borrador": {"Confirmado", "Cancelado"},
    "Confirmado": {"En Curso", "Cancelado"},
    "En Curso": {"Finalizado", "Cancelado"},
    "Finalizado": {"Liquidado"},
}


def cambiar_estado(servicio, nuevo_estado, usuario_id=None, motivo=None, force=False):
    anterior = servicio.estado
    if anterior == "Liquidado":
        raise ValueError("Una liquidación cerrada es inmutable")
    valid_states = {"Confirmado", "En Curso", "Finalizado", "Liquidado", "Cancelado"}
    if nuevo_estado not in valid_states:
        raise ValueError("Estado destino inválido")
    if nuevo_estado == "Cancelado" and (not motivo or not motivo.strip()):
        raise ValueError("La cancelación requiere un motivo auditado")
    if anterior == nuevo_estado:
        raise ValueError("El servicio ya tiene ese estado")

    allowed = nuevo_estado in TRANSITIONS.get(anterior, set())
    if not allowed and not force:
        raise ValueError(f"Transición no válida: {anterior} -> {nuevo_estado}")
    if not allowed and (not motivo or not motivo.strip()):
        raise ValueError("Cancelaciones y retrocesos requieren motivo auditado")

    servicio.estado = nuevo_estado
    db.session.add(
        HistorialEstadoServicio(
            empresa_id=g.empresa_id,
            servicio_id=servicio.id,
            estado_anterior=anterior,
            estado_nuevo=nuevo_estado,
            motivo=motivo,
            usuario_id=usuario_id,
        )
    )
