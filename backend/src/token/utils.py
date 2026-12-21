import datetime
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

    def check_cooldown(self, created_at: datetime.datetime, cooldown: datetime.timedelta) -> bool:
        """Check whether a token resend cooldown has elapsed.

        Args:
            created_at: Timestamp when the token was created.
            cooldown: Duration a user must wait before requesting another token.

        Returns:
            True if the cooldown has elapsed since ``created_at``.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        return created_at + cooldown <= now

    def check_expiry(self, expires_at: datetime.datetime) -> bool:
        """Check whether a token has expired.

        Args:
            expires_at: Timestamp when the token expires.

        Returns:
            True if ``expires_at`` is earlier than the current UTC time.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        return expires_at < now

    def calculate_remaining_cooldown(
        self, created_at: datetime.datetime, cooldown: datetime.timedelta
    ) -> int:
        """Calculate the remaining token resend cooldown in seconds.

        Args:
            created_at: Timestamp when the token was created.
            cooldown: Duration a user must wait before requesting another token.

        Returns:
            The remaining cooldown in seconds, or zero when it has elapsed.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        remaining = (created_at + cooldown) - now
        return max(0, int(remaining.total_seconds()))


@lru_cache
def get_token_utils() -> TokenUtils:
    """
    Return utility functions for the token package.
    """
    return TokenUtils()
