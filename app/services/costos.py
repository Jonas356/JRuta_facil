from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from flask import g

from app.models.costos import ParametroSistema, PrecioCombustible
from app.models.flota import Chofer, Vehiculo

DEFAULT_FUEL_PRICES = {"GASOLINA": Decimal("3.74"), "DIESEL": Decimal("3.72")}
EMPTY_KM_PENALTY = Decimal("2.00")


def _tenant_parameter(empresa_id: int, clave: str, default: Decimal) -> Decimal:
    parameter = ParametroSistema.query.filter_by(
        empresa_id=empresa_id,
        clave=clave,
    ).first()
    return Decimal(str(parameter.valor)) if parameter else default


def _fuel_price(empresa_id: int, fuel_type: str) -> Decimal:
    normalized_type = fuel_type.strip().upper()
    if normalized_type not in DEFAULT_FUEL_PRICES:
        raise ValueError(f"Tipo de combustible no soportado: {fuel_type}")
    price = (
        PrecioCombustible.query.filter_by(
            empresa_id=empresa_id, combustible=normalized_type.title()
        )
        .filter(PrecioCombustible.vigente_desde <= date.today())
        .order_by(PrecioCombustible.vigente_desde.desc())
        .first()
    )
    if price:
        return Decimal(str(price.precio))
    parameter_key = f"precio_combustible_{normalized_type.lower()}"
    return _tenant_parameter(
        empresa_id,
        parameter_key,
        DEFAULT_FUEL_PRICES.get(normalized_type, DEFAULT_FUEL_PRICES["GASOLINA"]),
    )


def _calculate(
    distance_empty_km: Decimal,
    distance_tour_km: Decimal,
    consumption_km_per_litre: Decimal,
    fuel_price_per_litre: Decimal,
    daily_per_diem: Decimal,
    days: int,
    eligible_people: int,
    tolls: Decimal,
    empty_km_penalty: Decimal = EMPTY_KM_PENALTY,
) -> dict[str, float]:
    distance_empty_km = Decimal(str(distance_empty_km))
    distance_tour_km = Decimal(str(distance_tour_km))
    consumption_km_per_litre = Decimal(str(consumption_km_per_litre))
    fuel_price_per_litre = Decimal(str(fuel_price_per_litre))
    daily_per_diem = Decimal(str(daily_per_diem))
    tolls = Decimal(str(tolls))
    empty_km_penalty = Decimal(str(empty_km_penalty))
    amounts = (
        distance_empty_km,
        distance_tour_km,
        consumption_km_per_litre,
        fuel_price_per_litre,
        daily_per_diem,
        tolls,
        empty_km_penalty,
    )
    if not all(amount.is_finite() for amount in amounts):
        raise ValueError("Distancias y costos deben ser valores finitos")
    if consumption_km_per_litre <= 0:
        raise ValueError("El rendimiento del vehículo debe ser mayor a cero")
    if days <= 0:
        raise ValueError("Los días deben ser mayores a cero")
    if eligible_people < 0:
        raise ValueError("La cantidad de personas con viático no puede ser negativa")
    if (
        min(
            distance_empty_km,
            distance_tour_km,
            fuel_price_per_litre,
            daily_per_diem,
            tolls,
            empty_km_penalty,
        )
        < 0
    ):
        raise ValueError("Distancias y costos deben ser valores no negativos")

    litres_cost = (
        (distance_empty_km + distance_tour_km) / consumption_km_per_litre * fuel_price_per_litre
    )
    per_diem_cost = daily_per_diem * days * eligible_people
    empty_km_cost = distance_empty_km * empty_km_penalty
    total = litres_cost + per_diem_cost + tolls + empty_km_cost

    def rounded(value: Decimal) -> float:
        return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    return {
        "costo_estimado": rounded(total),
        "costo_combustible": rounded(litres_cost),
        "costo_viaticos": rounded(per_diem_cost),
        "peajes": rounded(tolls),
        "penalizacion_km_vacio": rounded(empty_km_cost),
        "distancia_total_km": rounded(distance_empty_km + distance_tour_km),
    }


def calcular_costo_estimado(
    vehiculo_id: int,
    chofer_id: int,
    distancia_a_km: float,
    distancia_b_km: float,
    dias: int,
) -> dict[str, float]:
    empresa_id = getattr(g, "empresa_id", None)
    if empresa_id is None:
        raise RuntimeError("Se requiere un contexto de empresa para calcular costos")

    daily_per_diem = _tenant_parameter(
        empresa_id,
        "viatico_diario",
        Decimal("0"),
    )
    eligible_people = int(_tenant_parameter(empresa_id, "personas_derecho_viatico", Decimal("1")))
    return calcular_costo_para_solicitud(
        vehiculo_id=vehiculo_id,
        chofer_id=chofer_id,
        distancia_a_km=distancia_a_km,
        distancia_b_km=distancia_b_km,
        dias=dias,
        viatico_diario=float(daily_per_diem),
        personas_con_derecho=eligible_people,
    )


def calcular_costo_para_solicitud(
    vehiculo_id: int,
    chofer_id: int,
    distancia_a_km: float,
    distancia_b_km: float,
    dias: int,
    viatico_diario: float,
    personas_con_derecho: int,
) -> dict[str, float]:
    empresa_id = getattr(g, "empresa_id", None)
    if empresa_id is None:
        raise RuntimeError("Se requiere un contexto de empresa para calcular costos")
    vehicle = Vehiculo.query.filter_by(id=vehiculo_id, empresa_id=empresa_id).first()
    driver = Chofer.query.filter_by(id=chofer_id, empresa_id=empresa_id).first()
    if vehicle is None or driver is None:
        raise ValueError("Vehículo o chofer no encontrado en la empresa activa")
    fuel_type = (vehicle.combustible or "Gasolina").strip().upper()
    fuel_price = _fuel_price(empresa_id, fuel_type)
    return _calculate(
        distance_empty_km=Decimal(str(distancia_a_km)),
        distance_tour_km=Decimal(str(distancia_b_km)),
        consumption_km_per_litre=Decimal(str(vehicle.rendimiento_km_l)),
        fuel_price_per_litre=fuel_price,
        daily_per_diem=Decimal(str(viatico_diario)),
        days=dias,
        eligible_people=personas_con_derecho,
        tolls=_tenant_parameter(empresa_id, "peajes_ruta", Decimal("0")),
        empty_km_penalty=_tenant_parameter(
            empresa_id,
            "penalizacion_km_vacio",
            EMPTY_KM_PENALTY,
        ),
    )
