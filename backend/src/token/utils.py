import hashlib
import secrets
from functools import lru_cache

from src.constants import get_app_constants

constants = get_app_constants()


class TokenUtils:
    def __init__(self) -> None:
        pass

    def generate_url_token(self) -> str:
        """Generate a cryptographically secure URL-safe token.

        Returns:
            A URL-safe token generated using the configured number of random bytes.
        """
        return secrets.token_urlsafe(constants.URL_TOKEN_BYTE_COUNT)

    def hash_url_token(self, raw_token: str) -> str:
        """Hash a raw URL token with SHA-256.

        Args:
            raw_token: The token to hash.

        Returns:
            The SHA-256 digest as a lowercase hexadecimal string.
        """
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    def check_url_token(self, raw_token: str, hashed_token: str) -> bool:
        """Check whether a raw URL token matches its stored hash.

        Args:
            raw_token: The token to verify.
            hashed_token: The stored SHA-256 digest to compare against.

        Returns:
            True if the token's hash matches ``hashed_token``, otherwise False.
        """
        return self.hash_url_token(raw_token=raw_token) == hashed_token


@lru_cache
def get_token_utils() -> TokenUtils:
    """
    Return utility functions for the token package.
    """
    return TokenUtils()
