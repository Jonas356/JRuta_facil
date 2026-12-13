from flask_jwt_extended import create_access_token, create_refresh_token
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("La contraseña no puede estar vacía")
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    if not isinstance(password_hash, str) or not isinstance(password, str):
        return False
    return check_password_hash(password_hash, password)


def issue_token_pair(usuario_id: int, empresa_id: int, roles: list[str]) -> dict[str, str]:
    claims = {"empresa_id": empresa_id, "roles": roles}
    identity = str(usuario_id)
    return {
        "access_token": create_access_token(
            identity=identity,
            additional_claims=claims,
        ),
        "refresh_token": create_refresh_token(
            identity=identity,
            additional_claims=claims,
        ),
    }


def issue_access_token(usuario_id: int, empresa_id: int, roles: list[str]) -> str:
    return create_access_token(
        identity=str(usuario_id),
        additional_claims={"empresa_id": empresa_id, "roles": roles},
    )
