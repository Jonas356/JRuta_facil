-- Datos de demostración para app/templates/prueba.html.
-- Ejecutar en la base rutafacil después de aplicar schema.sql.
-- No borra datos; crea o actualiza únicamente estos registros de demo.
--
-- Empresa: se obtiene el ID con el SELECT final.
-- Administrador: admin.demo@rutafacil.test
-- Chofer: chofer.demo@rutafacil.test
-- Contraseña para ambas cuentas: RutaFacilDemo2026!
-- Credenciales exclusivas para desarrollo local; no usar en producción.

BEGIN;

DO $seed$
DECLARE
    v_empresa_id INTEGER;
    v_admin_id INTEGER;
    v_chofer_usuario_id INTEGER;
    v_chofer_id INTEGER;
    v_vehiculo_id INTEGER;
    v_paquete_id INTEGER;
    v_solicitud_id INTEGER;
    v_servicio_id INTEGER;
    v_role_id INTEGER;
    v_password_hash TEXT :=
        'scrypt:32768:8:1$psmEy8mH9GmDvnyz$4baf8500eaa4ea6fbe00e459a85cd63da5cf8ce4fefc506b0c9760747ea09b374f41849081b7a5ce214d4cf979e4ec478e294895afb0c03e4f1a5ce5dbb4efcc';
BEGIN
    INSERT INTO roles (nombre)
    VALUES ('Administrador'), ('Operador'), ('Chofer')
    ON CONFLICT (nombre) DO NOTHING;

    INSERT INTO empresas (
        nombre, nit, direccion_base_agencia, base_latitud, base_longitud, activo
    )
    VALUES (
        'RutaFácil Empresa Demo',
        '99000000001',
        'Base de demostración, La Paz',
        -16.5000000,
        -68.1193000,
        TRUE
    )
    ON CONFLICT (nit) DO UPDATE
    SET nombre = EXCLUDED.nombre,
        direccion_base_agencia = EXCLUDED.direccion_base_agencia,
        base_latitud = EXCLUDED.base_latitud,
        base_longitud = EXCLUDED.base_longitud,
        activo = TRUE
    RETURNING id INTO v_empresa_id;

    -- El resto de tablas usa RLS por empresa_id.
    PERFORM set_config('app.empresa_id', v_empresa_id::TEXT, TRUE);

    INSERT INTO usuarios (empresa_id, nombre, email, password_hash, activo)
    VALUES (
        v_empresa_id,
        'Administradora Demo',
        'admin.demo@rutafacil.test',
        v_password_hash,
        TRUE
    )
    ON CONFLICT (empresa_id, email) DO UPDATE
    SET nombre = EXCLUDED.nombre,
        password_hash = EXCLUDED.password_hash,
        activo = TRUE
    RETURNING id INTO v_admin_id;

    INSERT INTO usuarios (empresa_id, nombre, email, password_hash, activo)
    VALUES (
        v_empresa_id,
        'Chofer Demo',
        'chofer.demo@rutafacil.test',
        v_password_hash,
        TRUE
    )
    ON CONFLICT (empresa_id, email) DO UPDATE
    SET nombre = EXCLUDED.nombre,
        password_hash = EXCLUDED.password_hash,
        activo = TRUE
    RETURNING id INTO v_chofer_usuario_id;

    SELECT id INTO v_role_id FROM roles WHERE nombre = 'Administrador';
    INSERT INTO usuario_roles (usuario_id, rol_id)
    VALUES (v_admin_id, v_role_id)
    ON CONFLICT (usuario_id, rol_id) DO NOTHING;

    SELECT id INTO v_role_id FROM roles WHERE nombre = 'Chofer';
    INSERT INTO usuario_roles (usuario_id, rol_id)
    VALUES (v_chofer_usuario_id, v_role_id)
    ON CONFLICT (usuario_id, rol_id) DO NOTHING;

    INSERT INTO vehiculos (
        empresa_id, placa, tipo, capacidad, rendimiento_km_l, combustible,
        operativo, base_latitud, base_longitud
    )
    VALUES (
        v_empresa_id, 'DEMO-001', 'Minibús', 15, 8.50, 'Gasolina',
        TRUE, -16.5000000, -68.1193000
    )
    ON CONFLICT (empresa_id, placa) DO UPDATE
    SET tipo = EXCLUDED.tipo,
        capacidad = EXCLUDED.capacidad,
        rendimiento_km_l = EXCLUDED.rendimiento_km_l,
        combustible = EXCLUDED.combustible,
        operativo = TRUE,
        base_latitud = EXCLUDED.base_latitud,
        base_longitud = EXCLUDED.base_longitud
    RETURNING id INTO v_vehiculo_id;

    SELECT id INTO v_chofer_id
    FROM choferes
    WHERE empresa_id = v_empresa_id AND usuario_id = v_chofer_usuario_id
    LIMIT 1;

    IF v_chofer_id IS NULL THEN
        INSERT INTO choferes (
            empresa_id, usuario_id, nombre, licencia_categoria,
            licencia_vigencia, activo, carga_reciente
        )
        VALUES (
            v_empresa_id, v_chofer_usuario_id, 'Chofer Demo', 'C',
            CURRENT_DATE + 365, TRUE, 0
        )
        RETURNING id INTO v_chofer_id;
    ELSE
        UPDATE choferes
        SET nombre = 'Chofer Demo',
            licencia_categoria = 'C',
            licencia_vigencia = CURRENT_DATE + 365,
            activo = TRUE
        WHERE id = v_chofer_id;
    END IF;

    UPDATE documentacion_vehiculos
    SET vence = CURRENT_DATE + 10
    WHERE empresa_id = v_empresa_id
      AND vehiculo_id = v_vehiculo_id
      AND tipo = 'SOAT Demo';
    IF NOT FOUND THEN
        INSERT INTO documentacion_vehiculos (empresa_id, vehiculo_id, tipo, vence)
        VALUES (v_empresa_id, v_vehiculo_id, 'SOAT Demo', CURRENT_DATE + 10);
    END IF;

    UPDATE documentacion_vehiculos
    SET vence = CURRENT_DATE + 365
    WHERE empresa_id = v_empresa_id
      AND vehiculo_id = v_vehiculo_id
      AND tipo = 'Inspección Técnica Demo';
    IF NOT FOUND THEN
        INSERT INTO documentacion_vehiculos (empresa_id, vehiculo_id, tipo, vence)
        VALUES (
            v_empresa_id, v_vehiculo_id, 'Inspección Técnica Demo', CURRENT_DATE + 365
        );
    END IF;

    UPDATE documentacion_choferes
    SET vence = CURRENT_DATE + 10
    WHERE empresa_id = v_empresa_id
      AND chofer_id = v_chofer_id
      AND tipo = 'Licencia Demo';
    IF NOT FOUND THEN
        INSERT INTO documentacion_choferes (empresa_id, chofer_id, tipo, vence)
        VALUES (v_empresa_id, v_chofer_id, 'Licencia Demo', CURRENT_DATE + 10);
    END IF;

    SELECT id INTO v_paquete_id
    FROM paquetes_turisticos
    WHERE empresa_id = v_empresa_id AND nombre = 'Valle de la Luna Demo'
    LIMIT 1;

    IF v_paquete_id IS NULL THEN
        INSERT INTO paquetes_turisticos (
            empresa_id, nombre, destino_latitud, destino_longitud,
            distancia_estimada_km, viatico_diario, dias, activo
        )
        VALUES (
            v_empresa_id, 'Valle de la Luna Demo', -16.5660000, -68.0940000,
            24.00, 120.00, 1, TRUE
        )
        RETURNING id INTO v_paquete_id;
    ELSE
        UPDATE paquetes_turisticos
        SET destino_latitud = -16.5660000,
            destino_longitud = -68.0940000,
            distancia_estimada_km = 24.00,
            viatico_diario = 120.00,
            dias = 1,
            activo = TRUE
        WHERE id = v_paquete_id;
    END IF;

    SELECT id INTO v_solicitud_id
    FROM solicitudes
    WHERE empresa_id = v_empresa_id
      AND hotel_nombre = 'Hotel Demo RutaFácil'
    LIMIT 1;

    IF v_solicitud_id IS NULL THEN
        INSERT INTO solicitudes (
            empresa_id, paquete_id, pasajeros, personas_derecho_viatico,
            hotel_nombre, hotel_latitud, hotel_longitud, salida, retorno, estado
        )
        VALUES (
            v_empresa_id, v_paquete_id, 8, 2,
            'Hotel Demo RutaFácil', -16.5000000, -68.1500000,
            (CURRENT_DATE + 14 + TIME '08:00') AT TIME ZONE 'America/La_Paz',
            (CURRENT_DATE + 14 + TIME '12:00') AT TIME ZONE 'America/La_Paz',
            'Confirmada'
        )
        RETURNING id INTO v_solicitud_id;
    ELSE
        UPDATE solicitudes
        SET paquete_id = v_paquete_id,
            pasajeros = 8,
            personas_derecho_viatico = 2,
            hotel_latitud = -16.5000000,
            hotel_longitud = -68.1500000,
            salida = (CURRENT_DATE + 14 + TIME '08:00') AT TIME ZONE 'America/La_Paz',
            retorno = (CURRENT_DATE + 14 + TIME '12:00') AT TIME ZONE 'America/La_Paz',
            estado = 'Confirmada'
        WHERE id = v_solicitud_id;
    END IF;

    SELECT id INTO v_servicio_id
    FROM servicios
    WHERE empresa_id = v_empresa_id AND solicitud_id = v_solicitud_id
    LIMIT 1;

    IF v_servicio_id IS NULL THEN
        INSERT INTO servicios (
            empresa_id, solicitud_id, vehiculo_id, chofer_id, estado,
            distancia_a_km, distancia_b_km, duracion_estimada_min,
            costo_estimado, motivo
        )
        VALUES (
            v_empresa_id, v_solicitud_id, v_vehiculo_id, v_chofer_id, 'Confirmado',
            5.00, 24.00, 55.0, 480.00, 'Servicio de demostración'
        )
        RETURNING id INTO v_servicio_id;
    ELSE
        UPDATE servicios
        SET vehiculo_id = v_vehiculo_id,
            chofer_id = v_chofer_id,
            estado = 'Confirmado',
            distancia_a_km = 5.00,
            distancia_b_km = 24.00,
            duracion_estimada_min = 55.0,
            costo_estimado = 480.00,
            motivo = 'Servicio de demostración'
        WHERE id = v_servicio_id;
    END IF;

    INSERT INTO gastos_ruta (
        empresa_id, servicio_id, tipo, monto, fotografia_url,
        sincronizado, idempotency_key
    )
    VALUES (
        v_empresa_id, v_servicio_id, 'Combustible Demo', 35.00, NULL,
        TRUE, 'seed-prueba-menu-gasto-001'
    )
    ON CONFLICT (idempotency_key) DO UPDATE
    SET servicio_id = EXCLUDED.servicio_id,
        tipo = EXCLUDED.tipo,
        monto = EXCLUDED.monto,
        fotografia_url = EXCLUDED.fotografia_url,
        sincronizado = TRUE;
END
$seed$;

COMMIT;

SELECT
    e.id AS empresa_id_para_login,
    'admin.demo@rutafacil.test' AS usuario_administrador,
    'chofer.demo@rutafacil.test' AS usuario_chofer,
    'RutaFacilDemo2026!' AS contrasena_de_ambos
FROM empresas AS e
WHERE e.nit = '99000000001';
