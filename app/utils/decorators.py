from functools import wraps
from flask import g, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt

def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if not set(roles).intersection(claims.get("roles", [])):
                return jsonify({"error": "Permisos insuficientes"}), 403
            g.empresa_id = claims.get("empresa_id")
            return fn(*args, **kwargs)
        return wrapper
    return decorator
