import datetime
import logging
from typing import Any
lazy from uuid import UUID

from jwt.types import Options
from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import DBAPIError
from src.authentication.schemas.token import RefreshClaims
from src.config.database import DatabaseExceptionError, db_error
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.exceptions import InvalidJWTError
from src.token.refresh.models import RefreshToken
from src.token.refresh.repository import RefreshTokenRepository
from src.token.utils import get_token_utils
from src.user.exceptions import UserNotFoundError, UserNotVerifiedError
from src.user.repository import UserRepository
lazy from fastapi import Response
lazy from sqlalchemy.ext.asyncio import AsyncSession

settings = get_settings()

constants = get_app_constants()

logger = logging.getLogger(__name__)


class RefreshTokenService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repository = RefreshTokenRepository(db)
        self.user_repository = UserRepository(db)
        self.token_utils = get_token_utils()

    def attach(self, response: Response, raw_token: str) -> None:
        """Attach a refresh token to the response as an HttpOnly cookie.

        Args:
            response: The FastAPI response object to attach the cookie to.
            raw_token: The raw encoded refresh token to send to the client.
        """
        response.set_cookie(
            key=constants.REFRESH_TOKEN_COOKIE_NAME,
            value=raw_token,
            httponly=True,
            path=constants.REFRESH_TOKEN_COOKIE_PATH,
            secure=not settings.IS_DEV,
            samesite="strict",
            max_age=int(constants.REFRESH_TOKEN_EXPIRATION.total_seconds()),
            expires=int(constants.REFRESH_TOKEN_EXPIRATION.total_seconds()),
        )

    def detach(self, response: Response) -> None:
        """Detach the refresh token cookie from the response.

        Args:
            response: The FastAPI response object to detach the cookie from.
        """
        response.delete_cookie(
            key=constants.REFRESH_TOKEN_COOKIE_NAME,
            path=constants.REFRESH_TOKEN_COOKIE_PATH,
            secure=not settings.IS_DEV,
            httponly=True,
            samesite="strict",
        )

    async def generate(self, u_id: UUID) -> str:
        """Generate and persist a refresh token for a verified user.

        Requires the user to exist and have a verified email address. Creates a
        new active refresh token or replaces the user's existing one,
        invalidating the previous token. Only the token hash is stored.

        Args:
            u_id: UUID of the user to generate a token for.

        Returns:
            The raw encoded refresh token to send to the client, in an
            HttpOnly cookie.

        Raises:
            UserNotFoundError: If no user exists with the given ID.
            UserNotVerifiedError: If the user's email address is not verified.
            DatabaseExceptionError: If the database operation fails.
        """
        user = await self.user_repository.get_by_id(user_id=u_id)
        if user is None:
            raise UserNotFoundError(u_id=u_id)
        if user.email_verified_at is None:
            raise UserNotVerifiedError(u_id=u_id)
        raw_token = self.token_utils.generate_refresh_token(u_id=u_id)
        token_hash = self.token_utils.hash_url_token(raw_token=raw_token)
        stmt = insert(RefreshToken).values(
            user_id=u_id,
            token_hash=token_hash,
            expires_at=datetime.datetime.now(tz=datetime.UTC) + constants.REFRESH_TOKEN_EXPIRATION,
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_refresh_tokens_user_id",
            set_={
                "token_hash": token_hash,
                "expires_at": stmt.excluded.expires_at,
                "updated_at": datetime.datetime.now(tz=datetime.UTC),
            },
        )

        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                await self.db.execute(stmt)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error saving refresh token for user with id {u_id!s}",
                extra={**extra},
            )
            raise DatabaseExceptionError(exc) from exc
        return raw_token

    async def validate(
        self, raw_token: str, option_overrides: dict[str, Any] | None = None
    ) -> RefreshClaims:
        """Validate a raw refresh token and resolve its associated user.

        Checks that the token is the active stored token, then verifies the JWT,
        token type, issuer, and subject. Confirms that the subject matches the
        stored token owner and that the user exists with a verified email.

        Args:
            raw_token: The raw encoded refresh token to validate.
            option_overrides: A dictionary of options to override the default.

        Returns:
            The decoded JWT claims with the ``sub`` claim converted to a UUID.

        Raises:
            InvalidJWTError: If the token is not active, invalid, has an
                incorrect type or issuer, has an invalid or mismatched subject,
                belongs to a missing user, or the user's email is not verified.
        """
        base_options: dict[str, Any] = {
            "require": ["exp", "iat", "sub", "iss", "type", "jti"],
            "verify_signature": True,
            "verify_iat": True,
            "verify_exp": True,
            "verify_iss": True,
        }
        if option_overrides is not None:
            base_options.update(option_overrides)
        try:
            existing = await self.repository.get_by_token_hash(
                token_hash=self.token_utils.hash_url_token(raw_token=raw_token)
            )
            if existing is None:
                raise InvalidJWTError(reason="token not found")

            options = Options(**base_options)
            claims = self.token_utils.decode_jwt(token=raw_token, options=options)
            if claims["type"] != constants.REFRESH_TOKEN_COOKIE_TYPE:
                raise InvalidJWTError(reason="invalid token type claim")
            jti = self.token_utils.parse_claim_uuid(claim=claims["jti"])
            if jti is None:
                raise InvalidJWTError(reason="invalid jti claim")
            sub = self.token_utils.parse_claim_uuid(claim=claims["sub"])
            if sub is None:
                raise InvalidJWTError(reason="invalid subject claim")
            if sub != existing.user_id:
                raise InvalidJWTError(reason="subject claim does not match token owner")
            user = await self.user_repository.get_by_id(user_id=sub)
            if user is None:
                raise InvalidJWTError(reason="user not found")
            if user.email_verified_at is None:
                raise InvalidJWTError(reason="user email not verified")
            claims["sub"] = sub
            return RefreshClaims.model_validate(claims)
        except InvalidJWTError as exc:
            logger.exception(
                "error decoding refresh token",
            )
            raise exc
        except ValidationError as exc:
            logger.exception(
                "error validating refresh token claims",
            )
            raise InvalidJWTError(reason="invalid claims") from exc

    async def validate_no_expiry(self, raw_token: str) -> RefreshClaims:
        """Validate a raw refresh token without verifying its expiry.

        Delegates to ``validate`` with the ``verify_exp`` option disabled, so
        an expired token still passes the signature, type, issuer, and subject
        checks.

        Args:
            raw_token: The raw encoded refresh token to validate.

        Returns:
            The decoded JWT claims with the ``sub`` claim converted to a UUID.

        Raises:
            InvalidJWTError: If the token is not active, invalid, has an
                incorrect type or issuer, has an invalid or mismatched subject,
                belongs to a missing user, or the user's email is not verified.
        """
        option_overrides = {"verify_exp": False}
        return await self.validate(raw_token=raw_token, option_overrides=option_overrides)

    async def clear(self, u_id: UUID) -> None:
        """Delete the refresh token associated with a user.

        Args:
            u_id: UUID of the user whose refresh token should be removed.

        Raises:
            DatabaseExceptionError: If the database delete fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                await self.repository.delete_by_user_id(u_id=u_id)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error deleting refresh token for user with id {u_id!s}",
                extra={**extra},
            )
            raise DatabaseExceptionError(exc) from exc
