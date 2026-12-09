from flask import g
from app.extensions import db
from app.models.operacion import HistorialEstadoServicio

TRANSITIONS = {
    "Borrador": {"Confirmado"},
    "Confirmado": {"En Curso"},
    "En Curso": {"Finalizado"},
    "Finalizado": {"Liquidado"},
}

def cambiar_estado(servicio, nuevo_estado, usuario_id=None, motivo=None, force=False):
    anterior = servicio.estado
    allowed = nuevo_estado in TRANSITIONS.get(anterior, set())
    if nuevo_estado not in {"Confirmado", "En Curso", "Finalizado", "Liquidado"}:
        raise ValueError("Estado destino inválido")
    if anterior == nuevo_estado:
        raise ValueError("El servicio ya tiene ese estado")
    if not allowed and not force:
        raise ValueError(f"Transición no válida: {anterior} -> {nuevo_estado}")
    if not allowed and (not motivo or not motivo.strip()):
        raise ValueError("Cancelaciones y retrocesos requieren motivo auditado")
    if anterior == "Liquidado" or servicio.estado == "Liquidado":
        raise ValueError("Una liquidación cerrada es inmutable")
    servicio.estado = nuevo_estado
    db.session.add(HistorialEstadoServicio(
        empresa_id=g.empresa_id,
        servicio_id=servicio.id,
        estado_anterior=anterior,
        estado_nuevo=nuevo_estado,
        motivo=motivo,
        usuario_id=usuario_id,
    ))
