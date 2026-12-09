from decimal import Decimal

def calcular_costo(distancia_a_km, distancia_b_km, rendimiento_km_l,
                   precio_combustible, viatico_diario, dias,
                   personas_con_derecho, peajes_ruta=0):
    distancia_a = Decimal(str(distancia_a_km or 0))
    distancia_b = Decimal(str(distancia_b_km or 0))
    rendimiento = Decimal(str(rendimiento_km_l or 0))
    if rendimiento <= 0:
        raise ValueError("El rendimiento del vehículo debe ser mayor a cero")
    combustible = ((distancia_a + distancia_b) / rendimiento) * Decimal(str(precio_combustible or 0))
    viaticos = Decimal(str(viatico_diario or 0)) * Decimal(str(dias or 0)) * Decimal(str(personas_con_derecho or 0))
    total = combustible + viaticos + Decimal(str(peajes_ruta or 0)) + (distancia_a * Decimal("2.00"))
    return round(total, 2)
