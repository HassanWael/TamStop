import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@db:5432/game_store"
    )
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "change_me")
    JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    DEFAULT_USER_USERNAME = os.getenv("DEFAULT_USER_USERNAME", "admin")
    DEFAULT_USER_PASSWORD = os.getenv("DEFAULT_USER_PASSWORD", "password")
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000")

    @staticmethod
    def cors_origins_list() -> list[str]:
        return [o.strip() for o in Config.CORS_ORIGINS.split(",") if o.strip()]
