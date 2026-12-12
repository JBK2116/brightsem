from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class AppConstants:
    """
    Contains all constants to be used in the application.
    """

    MAX_EMAIL_LENGTH: int = 255
    MIN_EMAIL_LENGTH: int = 5
    MIN_PASSWORD_LENGTH: int = 8
    MAX_PASSWORD_LENGTH: int = 64
    MAX_PASSWORD_HASH_LENGTH: int = 255
    GOOGLE_SUB_MAX_LENGTH: int = 255


@lru_cache
def get_app_constants() -> AppConstants:
    """
    Returns an instance of AppConstants.
    """
    return AppConstants()
