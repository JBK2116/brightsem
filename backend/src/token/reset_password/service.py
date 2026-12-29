import datetime
import logging
lazy from uuid import UUID

from sqlalchemy import update
from sqlalchemy.exc import DBAPIError
from src.config.database import DatabaseExceptionError, db_error
from src.constants import get_app_constants
from src.token.reset_password.exceptions import (
    ResetPasswordTokenCooldownError,
    ResetPasswordTokenDuplicateError,
    ResetPasswordTokenInvalidError,
)
from src.token.reset_password.repository import ResetPasswordRepository
from src.token.reset_password.results import GenerateResetPasswordTokenResult
from src.token.utils import get_token_utils
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.reset_password.models import ResetPasswordToken

constants = get_app_constants()

logger = logging.getLogger(__name__)


class ResetPasswordTokenService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repository = ResetPasswordRepository(db)
        self.utils = get_token_utils()

    async def validate(self, raw_token: str) -> ResetPasswordToken:
        """Validate a raw reset password token and mark it as consumed.

        Args:
            raw_token: The raw token to validate.

        Returns:
            The matching :class:`ResetPasswordToken`, marked as consumed.

        Raises:
            ResetPasswordTokenInvalidError: If no matching token exists, the
                token has expired, or it was already consumed.
            DatabaseExceptionError: If the database operation fails.
        """
        hashed_token = self.utils.hash_url_token(raw_token=raw_token)
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                stmt = (
                    update(ResetPasswordToken)
                    .where(
                        ResetPasswordToken.token_hash == hashed_token,
                        ResetPasswordToken.consumed == False,  # noqa: E712
                        ResetPasswordToken.expires_at > datetime.datetime.now(tz=datetime.UTC),
                    )
                    .values(consumed=True)
                    .returning(ResetPasswordToken)
                )
                token = (await self.db.execute(stmt)).scalar_one_or_none()
                if token is None:
                    existing = await self.repository.get_by_token_hash(token_hash=hashed_token)
                    if existing is None:
                        raise ResetPasswordTokenInvalidError(reason="token not found")
                    if self.utils.check_expiry(expires_at=existing.expires_at):
                        raise ResetPasswordTokenInvalidError(reason="token has expired")
                    if existing.consumed:
                        raise ResetPasswordTokenInvalidError(reason="token already consumed")
                    raise ResetPasswordTokenInvalidError(reason="token validation failed")
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error validating reset password token with hash {hashed_token!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc
        return token

    async def generate(self, u_id: UUID) -> GenerateResetPasswordTokenResult:
        """Generate a reset password token for a user, creating or rotating it.

        Args:
            u_id: UUID of the user to generate a token for.

        Returns:
            The generated reset password token and its database record.

        Raises:
            ResetPasswordTokenCooldownError: If an existing token is still within
                the resend cooldown.
        """
        existing = await self.repository.get_by_user_id(u_id=u_id)
        if existing is None:
            return await self.__create(u_id=u_id)

        if not self.utils.check_cooldown(
            created_at=existing.created_at, cooldown=constants.RESET_PASSWORD_TOKEN_COOLDOWN
        ):
            raise ResetPasswordTokenCooldownError(
                cooldown_seconds=self.utils.calculate_remaining_cooldown(
                    created_at=existing.created_at,
                    cooldown=constants.RESET_PASSWORD_TOKEN_COOLDOWN,
                )
            )

        return await self.__rotate(u_id=u_id)

    async def __create(self, u_id: UUID) -> GenerateResetPasswordTokenResult:
        """Create and persist a new reset password token for a user.

        Args:
            u_id: UUID of the user to create a token for.

        Returns:
            The generated reset password token and its saved database record.

        Raises:
            ResetPasswordTokenDuplicateError: If a token with the same hash or user
                already exists.
            DatabaseExceptionError: If the database operation fails.
        """
        raw_token = self.utils.generate_url_token()
        db_token = ResetPasswordToken(
            token_hash=self.utils.hash_url_token(raw_token=raw_token),
            expires_at=datetime.datetime.now(tz=datetime.UTC)
            + constants.RESET_PASSWORD_TOKEN_EXPIRATION,
            user_id=u_id,
        )
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                db_token = await self.repository.save(token=db_token)
        except DBAPIError as exc:
            extra = db_error(exc)
            if (
                extra["sqlstate"] == "23505"
                and extra["constraint_name"] == "uq_reset_password_tokens_token_hash"
            ):
                raise ResetPasswordTokenDuplicateError(u_id=u_id) from exc
            if (
                extra["sqlstate"] == "23505"
                and extra["constraint_name"] == "uq_reset_password_tokens_user_id"
            ):
                raise ResetPasswordTokenDuplicateError(u_id=db_token.user_id) from exc
            logger.exception(
                f"error creating reset password token for user with id {u_id!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc

        return GenerateResetPasswordTokenResult(raw_token=raw_token, db_token=db_token)

    async def __rotate(self, u_id: UUID) -> GenerateResetPasswordTokenResult:
        """Rotate the reset password token associated with a user.

        Args:
            u_id: UUID of the user whose reset password token will be replaced.

        Returns:
            The newly generated reset password token and its database record.

        Raises:
            DatabaseExceptionError: If the database operation fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                await self.repository.delete_by_user_id(u_id=u_id)
                return await self.__create(u_id=u_id)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error rotating reset password token for user with id {u_id!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc
