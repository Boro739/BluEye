import logging
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str

    # Firebase
    FIREBASE_PROJECT_ID: str
    FIREBASE_CLIENT_EMAIL: str
    FIREBASE_PRIVATE_KEY: str

    # Notifications / internal admin API key
    NOTIF_API_KEY: str

    # OpenWeather
    OPENWEATHER_API_KEY: str

    # JWT
    # NOTE: JWT_SECRET must be set in .env — a default is provided only so the
    # app doesn't blow up at import time in CI/build steps. `validate_runtime`
    # is called from the FastAPI lifespan and WILL raise if the default is
    # still in use when the server actually starts.
    JWT_SECRET: str = "changeme-set-in-env"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24h

    # CORS — comma separated list. Default "*" is only acceptable for dev.
    CORS_ORIGINS: str = "*"

    # Runtime environment ("dev" | "prod")
    APP_ENV: str = "dev"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    def validate_runtime(self) -> None:
        """Fail fast on insecure configuration at server startup."""
        if len(self.JWT_SECRET) < 32 or self.JWT_SECRET == "changeme-set-in-env":
            raise RuntimeError(
                "JWT_SECRET is missing or shorter than 32 characters. "
                "Generate one with: openssl rand -hex 32"
            )
        if self.APP_ENV == "prod" and self.CORS_ORIGINS.strip() == "*":
            logger.warning("APP_ENV=prod but CORS_ORIGINS=* — tighten for production")

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.CORS_ORIGINS.strip()
        if raw == "*" or not raw:
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


settings = Settings()
