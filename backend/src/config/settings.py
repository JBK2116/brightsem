import logging
from typing import Annotated

from anyio.functools import lru_cache
from pydantic import AfterValidator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

__LOG_LEVELS = [0, 10, 20, 30, 40, 50]


def validate_log_level(value: int) -> int:
    """
    Validates that the log level is one of the allowed values.
    """
    if value not in __LOG_LEVELS:
        raise ValueError(f"invalid log level: {value}. Must be one of {__LOG_LEVELS}.")
    return value


def validate_jwt_secret(value: str) -> str:
    """
    Validates that the JWT secret is 32 bytes.
    """
    try:
        raw = bytes.fromhex(value)
    except ValueError as exc:
        raise ValueError("JWT secret must be a valid hexadicmal string.") from exc
    if len(raw) != 32:
        raise ValueError("JWT secret must be 32 bytes.")
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    IS_DEV: bool
    LOG_LEVEL: Annotated[int, Field(default=logging.ERROR), AfterValidator(validate_log_level)]
    JWT_SECRET: Annotated[str, Field(default=""), AfterValidator(validate_jwt_secret)]
    JWT_ISSUER: str = "brightsem"
    JWT_ALGORITHM: str = "HS256"
    SENDGRID_API_KEY: str
    SENDGRID_EMAIL_FROM: str = "support@brightsem.com"
    DB_USER: str
    DB_NAME: str
    DB_PASSWORD: str
    DB_PORT: int
    DB_HOST: str


@lru_cache
def get_settings() -> Settings:
    """
    Gets the application settings. Cached for easy access throughout the app.
    """
    return Settings()
