import logging
from typing import Any, TypedDict

import requests
from flask import current_app

logger = logging.getLogger(__name__)


class RouteLeg(TypedDict):
    distance_km: float
    duration_min: float
    geometry: dict[str, Any] | None
    fuente_distancia: str


class RouteUnavailableError(RuntimeError):
    """Raised when OSRM returns no usable route."""


def _validate_coordinate(coordinate: tuple[float, float]) -> tuple[float, float]:
    if len(coordinate) != 2:
        raise ValueError("Cada coordenada debe contener longitud y latitud")
    longitude, latitude = map(float, coordinate)
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise ValueError("Coordenadas fuera de rango")
    return longitude, latitude


def route_leg(
    origin_lng_lat: tuple[float, float],
    destination_lng_lat: tuple[float, float],
) -> RouteLeg:
    origin = _validate_coordinate(origin_lng_lat)
    destination = _validate_coordinate(destination_lng_lat)
    coordinates = f"{origin[0]},{origin[1]};{destination[0]},{destination[1]}"
    url = f"{current_app.config['OSRM_URL']}/route/v1/driving/{coordinates}"
    response = requests.get(
        url,
        params={"overview": "full", "geometries": "geojson"},
        timeout=5,
    )
    response.raise_for_status()
    payload = response.json()
    routes = payload.get("routes")
    if payload.get("code") != "Ok" or not routes:
        raise RouteUnavailableError("OSRM no encontró una ruta")
    route = routes[0]
    return {
        "distance_km": round(float(route["distance"]) / 1000.0, 2),
        "duration_min": round(float(route["duration"]) / 60.0, 1),
        "geometry": route.get("geometry"),
        "fuente_distancia": "osrm",
    }


def calculate_tramos(
    base_coords: tuple[float, float],
    hotel_coords: tuple[float, float],
    destino_coords: tuple[float, float],
    distancia_estimada_b: float,
) -> tuple[RouteLeg, RouteLeg]:
    fallback_a: RouteLeg = {
        "distance_km": 0.0,
        "duration_min": 0.0,
        "geometry": None,
        "fuente_distancia": "fallback",
    }
    fallback_b: RouteLeg = {
        "distance_km": round(float(distancia_estimada_b or 0), 2),
        "duration_min": 0.0,
        "geometry": None,
        "fuente_distancia": "fallback",
    }
    try:
        tramo_a = route_leg(base_coords, hotel_coords)
        tramo_b = route_leg(hotel_coords, destino_coords)
    except (
        requests.RequestException,
        RouteUnavailableError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:
        logger.warning("OSRM no disponible; se usa distancia estimada del paquete: %s", exc)
        return fallback_a, fallback_b
    return tramo_a, tramo_b
