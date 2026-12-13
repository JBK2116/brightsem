import logging

from anyio.functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    IS_DEV: bool
    LOG_LEVEL: int = logging.ERROR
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
