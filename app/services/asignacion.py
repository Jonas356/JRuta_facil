from datetime import timedelta
from app.extensions import db
from app.models.flota import Vehiculo, Chofer, DocumentacionVehiculo, DocumentacionChofer
from app.models.operacion import Solicitud, Servicio
from app.models.costos import PrecioCombustible
from app.services.costos import calcular_costo
from app.utils.osrm import calculate_tramos

def overlap(salida, retorno, salida2, retorno2):
    fin_con_alistamiento = retorno + timedelta(minutes=30)
    return salida < (retorno2 + timedelta(minutes=30)) and fin_con_alistamiento > salida2

def generar_top3(solicitud, peajes_ruta=0):
    hora_fin = solicitud.retorno + timedelta(minutes=30)
    vehicles = Vehiculo.query.filter_by(operativo=True).filter(
        Vehiculo.capacidad >= solicitud.pasajeros
    ).all()
    result = []
    base = (solicitud.empresa_id, solicitud.empresa_id)
    for vehiculo in vehicles:
        vencidos = [d for d in DocumentacionVehiculo.query.filter_by(vehiculo_id=vehiculo.id).all()
                    if d.vence and d.vence < solicitud.salida.date()]
        if vencidos:
            continue
        solapes = Servicio.query.filter_by(vehiculo_id=vehiculo.id).all()
        vehicle_request_times = [(Solicitud.query.filter_by(id=s.solicitud_id).first()) for s in solapes]
        if any(overlap(solicitud.salida, hora_fin, s.salida, s.retorno)
               for s in vehicle_request_times if s is not None):
            continue
        choferes = Chofer.query.filter_by(activo=True).all()
        for chofer in choferes:
            if chofer.licencia_vigencia < solicitud.salida.date():
                continue
            if DocumentacionChofer.query.filter_by(chofer_id=chofer.id).filter(
                    DocumentacionChofer.vence < solicitud.salida.date()).first():
                continue
            categoria = (chofer.licencia_categoria or "").upper()
            tipo = (vehiculo.tipo or "").upper()
            compatible = categoria in tipo or tipo in categoria or categoria in {"A", "B", "C", "M"}
            if not compatible:
                continue
            chofer_solapes = Servicio.query.filter_by(chofer_id=chofer.id).all()
            chofer_request_times = [(Solicitud.query.filter_by(id=s.solicitud_id).first()) for s in chofer_solapes]
            if any(overlap(solicitud.salida, hora_fin, s.salida, s.retorno)
                   for s in chofer_request_times if s is not None):
                continue
            descanso_violation = any(
                abs((s.retorno - solicitud.salida).total_seconds()) < 8 * 3600
                or abs((solicitud.retorno - s.salida).total_seconds()) < 8 * 3600
                for s in chofer_request_times if s is not None
            )
            if descanso_violation:
                continue
            base_coords = (float(vehiculo.base_longitud or 0), float(vehiculo.base_latitud or 0))
            hotel_coords = (float(solicitud.hotel_longitud), float(solicitud.hotel_latitud))
            paquete = solicitud.paquete
            destino_coords = (float(paquete.destino_longitud), float(paquete.destino_latitud))
            tramo_a, tramo_b = calculate_tramos(base_coords, hotel_coords, destino_coords, float(paquete.distancia_estimada_km))
            precio = db.session.query(PrecioCombustible).filter_by(empresa_id=solicitud.empresa_id).order_by(
                PrecioCombustible.vigente_desde.desc()).first()
            costo = calcular_costo(
                tramo_a["distance_km"], tramo_b["distance_km"], vehiculo.rendimiento_km_l,
                precio.precio if precio else 0, paquete.viatico_diario, paquete.dias,
                solicitud.personas_derecho_viatico, peajes_ruta,
            )
            result.append({
                "vehiculo_id": vehiculo.id, "chofer_id": chofer.id,
                "costo_estimado": float(costo), "distancia_a_km": tramo_a["distance_km"],
                "distancia_b_km": tramo_b["distance_km"], "geometry": tramo_b["geometry"],
                "chofer_carga_reciente": chofer.carga_reciente,
            })
    return sorted(result, key=lambda r: (r["costo_estimado"], r["chofer_carga_reciente"]))[:3]
