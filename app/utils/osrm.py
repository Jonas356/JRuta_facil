import logging
import requests
from flask import current_app

logger = logging.getLogger(__name__)

def route_leg(origin_lng_lat, destination_lng_lat, timeout=5):
    if not origin_lng_lat or not destination_lng_lat:
        raise ValueError("Coordenadas incompletas")
    coordinates = f"{origin_lng_lat[0]},{origin_lng_lat[1]};{destination_lng_lat[0]},{destination_lng_lat[1]}"
    url = f"{current_app.config['OSRM_URL']}/route/v1/driving/{coordinates}"
    response = requests.get(url, params={"overview": "full", "geometries": "geojson"}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise ValueError("OSRM no encontró una ruta")
    route = payload["routes"][0]
    return {
        "distance_km": round(float(route["distance"]) / 1000, 2),
        "duration_min": round(float(route["duration"]) / 60, 1),
        "geometry": route["geometry"],
    }

def calculate_tramos(base_coords, hotel_coords, destino_coords, distancia_estimada_b):
    tramo_a = {"distance_km": 0.0, "duration_min": 0.0, "geometry": None}
    tramo_b = {"distance_km": float(distancia_estimada_b or 0), "duration_min": 0.0, "geometry": None}
    if base_coords and base_coords != (0.0, 0.0) and hotel_coords and hotel_coords != (0.0, 0.0):
        try:
            tramo_a = route_leg(base_coords, hotel_coords)
        except (requests.RequestException, ValueError, KeyError) as exc:
            logger.warning("Fallback OSRM tramo A: %s", exc)
    else:
        logger.warning("Fallback OSRM tramo A: coordenadas base u hotel no disponibles")
    if hotel_coords and hotel_coords != (0.0, 0.0) and destino_coords and destino_coords != (0.0, 0.0):
        try:
            tramo_b = route_leg(hotel_coords, destino_coords)
        except (requests.RequestException, ValueError, KeyError) as exc:
            logger.warning("Fallback OSRM tramo B: %s", exc)
            tramo_b = {"distance_km": float(distancia_estimada_b or 0), "duration_min": 0.0, "geometry": None}
    else:
        tramo_b = {"distance_km": float(distancia_estimada_b or 0), "duration_min": 0.0, "geometry": None}
    return tramo_a, tramo_b
