from marshmallow import fields, validate

from app.extensions import ma


class SolicitudSchema(ma.Schema):
    paquete_id = fields.Integer(required=True)
    pasajeros = fields.Integer(required=True, validate=validate.Range(min=1))
    personas_derecho_viatico = fields.Integer(load_default=0, validate=validate.Range(min=0))
    hotel_nombre = fields.String(required=True)
    hotel_latitud = fields.Float(required=True)
    hotel_longitud = fields.Float(required=True)
    salida = fields.DateTime(required=True)
    retorno = fields.DateTime(required=True)
