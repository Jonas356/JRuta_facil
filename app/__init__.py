import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from app.extensions import db, migrate, ma, jwt
from app.utils.tenant import tenant_middleware

def create_app(config_name=None):
    app = Flask(__name__)
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")
    configurations = {
        "development": "app.config.DevelopmentConfig",
        "testing": "app.config.TestingConfig",
        "production": "app.config.ProductionConfig",
    }
    app.config.from_object(configurations.get(config_name, configurations["development"]))

    db.init_app(app)
    migrate.init_app(app, db)
    ma.init_app(app)
    jwt.init_app(app)
    CORS(app)
    tenant_middleware(app, db)

    from app.blueprints.auth.routes import bp as auth_bp
    from app.blueprints.admin.routes import bp as admin_bp
    from app.blueprints.flota.routes import bp as flota_bp
    from app.blueprints.operaciones.routes import bp as operaciones_bp
    from app.blueprints.chofer.routes import bp as chofer_bp
    from app.blueprints.reportes.routes import bp as reportes_bp
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(flota_bp, url_prefix="/api/flota")
    app.register_blueprint(operaciones_bp, url_prefix="/api/operaciones")
    app.register_blueprint(chofer_bp, url_prefix="/api/chofer")
    app.register_blueprint(reportes_bp, url_prefix="/api/reportes")

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Recurso no encontrado"}), 404

    @app.errorhandler(409)
    def conflict(error):
        return jsonify({"error": "Conflicto"}), 409

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({"error": "Entidad no procesable"}), 422

    @app.errorhandler(500)
    def internal(error):
        app.logger.exception("Error interno")
        return jsonify({"error": "Error interno"}), 500

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "osrm": app.config["OSRM_URL"]})

    @app.get("/")
    def pwa():
        return send_from_directory(app.static_folder, "index.html")

    return app
