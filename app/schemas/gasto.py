from marshmallow import fields, validate

from app.extensions import ma


class GastoSchema(ma.Schema):
    tipo = fields.String(required=True)
    monto = fields.Decimal(required=True, as_string=True, validate=validate.Range(min=0))
    fotografia_url = fields.String(load_default=None)
    idempotency_key = fields.String(required=True)


class SyncSchema(ma.Schema):
    idempotency_key = fields.String(required=True)
    tipo = fields.String(required=True)
    payload = fields.Dict(required=True)
