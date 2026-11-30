from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MealRelay API"
    database_url: str
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    allocation_acceptance_timeout_minutes: int = Field(default=30, ge=1, le=1440)
    allocation_expiry_poll_seconds: int = Field(default=30, ge=5, le=3600)
    handover_code_secret: str = Field(min_length=32)

    model_config = SettingsConfigDict(env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore")

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("backend_cors_origins")
    @classmethod
    def reject_wildcard_cors_with_credentials(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("BACKEND_CORS_ORIGINS must list explicit origins; wildcard CORS is not supported")
        return value

    @field_validator("handover_code_secret")
    @classmethod
    def reject_placeholder_handover_secret(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized in {
            "mealrelay-local-handover-secret-change-me",
            "replace-this-with-a-long-random-local-secret",
            "change-me",
            "changeme",
        }:
            raise ValueError("HANDOVER_CODE_SECRET must be replaced with a unique random value")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
