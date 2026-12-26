"""Application settings loaded from environment variables."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration with defaults and env variable overrides."""

    # Database
    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/dhaba_express"

    # Security
    SECRET_KEY: SecretStr = Field(min_length=32)
    ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Kitchen
    STOVES: int = Field(default=2, ge=1, le=2)

    # Payment (pretend cash company)
    PAYMENT_TIMEOUT: int = 2  # seconds

    # Weather API (dedicated weather service, configurable)
    WEATHER_URL: str = "https://api.open-meteo.com/v1/forecast"
    WEATHER_API_KEY: str | None = None

    # Google Maps Platform
    GOOGLE_MAPS_API_KEY: str | None = None
    RESTAURANT_ADDRESS: str | None = None
    GOOGLE_MAPS_DISTANCE_URL: str = "https://maps.googleapis.com/maps/api/distancematrix/json"

    # Rate limiting
    RATE_LIMIT_DEFAULT: str = "60/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_SENSITIVE: str = "30/minute"
    RATE_LIMIT_STORAGE_URI: str = "memory://"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000"
    WS_ALLOW_QUERY_TOKEN: bool = False

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip() and origin.strip() != "*"]

    @field_validator("SECRET_KEY")
    @classmethod
    def reject_example_secret(cls, value: SecretStr) -> SecretStr:
        if value.get_secret_value().startswith("change-me"):
            raise ValueError("Configure a deployment-specific secret key")
        return value

    # Notifications (in-app only for V1)
    ENABLE_EMAIL_NOTIFICATIONS: bool = False
    ENABLE_WHATSAPP_NOTIFICATIONS: bool = False
    ENABLE_SMS_NOTIFICATIONS: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
