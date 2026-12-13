from marshmallow import fields

from app.extensions import ma


class AsignacionSchema(ma.Schema):
    vehiculo_id = fields.Integer(required=True)
    chofer_id = fields.Integer(required=True)


class CambioEstadoSchema(ma.Schema):
    estado = fields.String(required=True)
    motivo = fields.String(load_default=None)
    cancelacion_retroceso = fields.Boolean(load_default=False)
