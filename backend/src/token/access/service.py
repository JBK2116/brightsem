import logging
from typing import Any
lazy from uuid import UUID

from jwt.types import Options
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.exceptions import InvalidJWTError
from src.token.utils import get_token_utils
lazy from fastapi import Response

settings = get_settings()

constants = get_app_constants()

logger = logging.getLogger(__name__)


class AccessTokenService:
    def __init__(self) -> None:
        self.token_utils = get_token_utils()

    def generate(self, u_id: UUID) -> str:
        """Generate a signed access token JWT for a user.

        Args:
            u_id: UUID of the user the token is issued to.

        Returns:
            The HS256-signed access token JWT string.
        """
        return self.token_utils.generate_access_token(u_id=u_id)

    def attach(self, response: Response, raw_token: str) -> None:
        """Attach an access token to the response as an HttpOnly cookie.

        Args:
            response: The FastAPI response object to attach the cookie to.
            raw_token: The raw encoded access token to send to the client.
        """
        response.set_cookie(
            key=constants.ACCESS_TOKEN_COOKIE_NAME,
            value=raw_token,
            httponly=True,
            path=constants.ACCESS_TOKEN_COOKIE_PATH,
            secure=not settings.IS_DEV,
            samesite="strict",
            max_age=int(constants.ACCESS_TOKEN_EXPIRATION.total_seconds()),
            expires=int(constants.ACCESS_TOKEN_EXPIRATION.total_seconds()),
        )

    def detach(self, response: Response) -> None:
        """Detach the access token cookie from the response.

        Args:
            response: The FastAPI response object to detach the cookie from.
        """
        response.delete_cookie(
            key=constants.ACCESS_TOKEN_COOKIE_NAME,
            path=constants.ACCESS_TOKEN_COOKIE_PATH,
            secure=not settings.IS_DEV,
            httponly=True,
            samesite="strict",
        )

    def validate(self, token: str) -> dict[str, Any]:
        """Validate a raw access token and return its decoded claims.

        Verifies the JWT signature and time-based claims, then checks the token
        type, issuer, and subject. Does not query the database for user state.

        Args:
            token: The raw encoded access token to validate.

        Returns:
            The decoded JWT claims with the ``sub`` claim converted to a UUID.

        Raises:
            InvalidJWTError: If the token cannot be verified or decoded, or its
                type, issuer, or subject claim is invalid.
        """
        try:
            options = Options(
                require=["exp", "iat", "sub", "iss", "type", "jti"],
                verify_signature=True,
                verify_iat=True,
                verify_exp=True,
                verify_iss=True,
            )
            claims = self.token_utils.decode_jwt(token=token, options=options)
            if claims["type"] != constants.ACCESS_TOKEN_COOKIE_TYPE:
                raise InvalidJWTError(reason="invalid token type claim")
            sub = self.token_utils.parse_claim_uuid(claim=claims["sub"])
            if sub is None:
                raise InvalidJWTError(reason="invalid subject claim")
            jti = self.token_utils.parse_claim_uuid(claim=claims["jti"])
            if jti is None:
                raise InvalidJWTError(reason="invalid jti claim")
            claims["sub"] = sub
            return claims
        except InvalidJWTError as exc:
            logger.exception(
                "error decoding access token",
            )
            raise exc
