import datetime
import hashlib
import secrets
from functools import lru_cache
from typing import Any
lazy from uuid import UUID, uuid4

import jwt
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.exceptions import InvalidJWTError
lazy from jwt.types import Options

settings = get_settings()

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

    def generate_refresh_token(self, u_id: UUID) -> str:
        """Generate a signed refresh token JWT for a user.

        Args:
            u_id: UUID of the user the token is issued to.

        Returns:
            An HS256-signed JWT containing the user ID, issued-at time, and expiry claims.
        """
        return jwt.encode(
            payload={
                "sub": str(u_id),
                "iat": datetime.datetime.now(tz=datetime.UTC),
                "type": constants.REFRESH_TOKEN_COOKIE_TYPE,
                "exp": datetime.datetime.now(tz=datetime.UTC) + constants.REFRESH_TOKEN_EXPIRATION,
                "iss": settings.JWT_ISSUER,
                "jti": str(uuid4()),
            },
            key=settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM,
        )

    def decode_jwt(self, token: str, options: Options | None = None) -> dict[str, Any]:
        """Decode and verify an access or refresh token JWT.

        Validates the token's signature, algorithm, and time-based claims using
        the configured secret.

        Args:
            token: The raw encoded access or refresh token.

        Returns:
            The decoded JWT claims.

        Raises:
            InvalidJWTError: If the token cannot be verified or decoded.
        """
        try:
            return jwt.decode(
                jwt=token,
                key=settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM],
                options=options,
                issuer=settings.JWT_ISSUER,
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidJWTError(reason=str(exc)) from exc

    def generate_access_token(self, u_id: UUID) -> str:
        return jwt.encode(
            payload={
                "sub": str(u_id),
                "iat": datetime.datetime.now(tz=datetime.UTC),
                "type": constants.ACCESS_TOKEN_COOKIE_TYPE,
                "exp": datetime.datetime.now(tz=datetime.UTC) + constants.ACCESS_TOKEN_EXPIRATION,
                "iss": settings.JWT_ISSUER,
                "jti": str(uuid4()),
            },
            key=settings.JWT_SECRET,
            algorithm=settings.JWT_ALGORITHM,
        )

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

    def parse_claim_uuid(self, claim: str | None) -> UUID | None:
        """Parse a JWT claim value into a UUID.

        Args:
            claim: The ``claim`` value to parse, or None when missing.

        Returns:
            The parsed UUID, or None if the value is missing or not a valid UUID string.
        """
        if claim is None:
            return None
        try:
            return UUID(claim)
        except ValueError:
            return None


@lru_cache
def get_token_utils() -> TokenUtils:
    """
    Return utility functions for the token package.
    """
    return TokenUtils()
