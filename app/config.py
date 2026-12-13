import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_SECRET_KEY = "local-development-flask-secret-change-before-deploy"
DEFAULT_JWT_SECRET_KEY = "local-development-jwt-secret-change-before-deploy"


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", DEFAULT_SECRET_KEY)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", DEFAULT_JWT_SECRET_KEY)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://rutafacil:rutafacil@localhost:5432/rutafacil"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    OSRM_URL = os.getenv("OSRM_URL", "http://127.0.0.1:5001").rstrip("/")
    CORS_ORIGINS = [
        origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()
    ]
    JWT_ACCESS_TOKEN_EXPIRES = 900
    JWT_REFRESH_TOKEN_EXPIRES = 2592000
    JWT_TOKEN_LOCATION = ["headers", "cookies"]
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_CSRF_CHECK_FORM = True
    JWT_COOKIE_SAMESITE = "Lax"
    JWT_COOKIE_SECURE = False
    JWT_ACCESS_COOKIE_PATH = "/"
    JWT_REFRESH_COOKIE_PATH = "/api/auth"
    JWT_REFRESH_CSRF_COOKIE_PATH = "/"
    JWT_ACCESS_CSRF_HEADER_NAME = "X-CSRF-TOKEN"
    JWT_REFRESH_CSRF_HEADER_NAME = "X-CSRF-TOKEN"


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")


class ProductionConfig(BaseConfig):
    DEBUG = False
    JWT_COOKIE_SECURE = True

    @classmethod
    def validate(cls):
        if (
            cls.SECRET_KEY == DEFAULT_SECRET_KEY
            or cls.JWT_SECRET_KEY == DEFAULT_JWT_SECRET_KEY
            or len(cls.SECRET_KEY) < 32
            or len(cls.JWT_SECRET_KEY) < 32
        ):
            raise RuntimeError(
                "SECRET_KEY y JWT_SECRET_KEY deben ser secretos únicos de al menos 32 caracteres"
            )
        if "*" in cls.CORS_ORIGINS:
            raise RuntimeError("CORS_ORIGINS debe restringirse en producción")
