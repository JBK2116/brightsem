import datetime
import logging
lazy from uuid import UUID

from sqlalchemy.exc import DBAPIError
from src.config.database import DatabaseExceptionError, db_error
from src.constants import get_app_constants
from src.token.utils import get_token_utils
from src.token.verify_email.exceptions import (
    UserAlreadyVerifiedError,
    VerifyEmailTokenCooldownError,
    VerifyEmailTokenDuplicateError,
    VerifyEmailTokenInvalidError,
)
from src.token.verify_email.repository import VerifyEmailRepository
from src.token.verify_email.results import GenerateVerifyEmailTokenResult
from src.user.repository import UserRepository
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.verify_email.models import VerifyEmailToken

constants = get_app_constants()

logger = logging.getLogger(__name__)


class VerifyEmailTokenService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repository = VerifyEmailRepository(db)
        self.user_repository = UserRepository(db)
        self.utils = get_token_utils()

    async def validate(self, raw_token: str) -> VerifyEmailToken:
        """Validate a raw verification token and mark it as consumed.

        Args:
            raw_token: The raw token to validate.

        Returns:
            The matching :class:`VerifyEmailToken`, marked as consumed.

        Raises:
            VerifyEmailTokenInvalidError: If no matching token exists, the
                token has expired, or it was already consumed.
            DatabaseExceptionError: If the database operation fails.
        """
        token_hash = self.utils.hash_url_token(raw_token=raw_token)

        existing = await self.repository.get_by_token_hash(token_hash=token_hash)
        if existing is None:
            raise VerifyEmailTokenInvalidError(raw_token=raw_token, reason="token not found")

        if self.__check_expiry(expires_at=existing.expires_at):
            raise VerifyEmailTokenInvalidError(raw_token=raw_token, reason="token has expired")

        if existing.consumed:
            raise VerifyEmailTokenInvalidError(raw_token=raw_token, reason="token already consumed")

        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                existing.consumed = True
                existing = await self.repository.save(token=existing)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error marking verify email token with hash {token_hash!s} as consumed",
                extra={**extra},
            )
            raise DatabaseExceptionError(exc) from exc

        return existing

    async def generate(self, u_id: UUID) -> GenerateVerifyEmailTokenResult:
        """Generate a verification token for a user, creating or rotating it.

        Args:
            u_id: UUID of the user to generate a token for.

        Returns:
            The generated verification token and its database record.

        Raises:
            VerifyEmailTokenCooldownError: If an existing token is still within
                the resend cooldown.
            UserAlreadyVerifiedError: If the user's email is already verified.
        """
        existing = await self.repository.get_by_user_id(u_id=u_id)
        if existing is None:
            return await self.__create(u_id=u_id)

        if existing.user.email_verified_at is not None:
            raise UserAlreadyVerifiedError(u_id=existing.user_id)

        if not self.__check_cooldown(created_at=existing.created_at):
            raise VerifyEmailTokenCooldownError(
                cooldown_seconds=self.__calculate_remaining_cooldown(created_at=existing.created_at)
            )

        return await self.__rotate(u_id=u_id)

    async def __create(self, u_id: UUID) -> GenerateVerifyEmailTokenResult:
        """Create and persist a new verification token for a user.

        Args:
            u_id: UUID of the user to create a token for.

        Returns:
            The generated verification token and its saved database record.

        Raises:
            VerifyEmailTokenDuplicateError: If a token with the same hash or user
                already exists.
            DatabaseExceptionError: If the database operation fails.
        """
        raw_token = self.utils.generate_url_token()
        db_token = VerifyEmailToken(
            token_hash=self.utils.hash_url_token(raw_token=raw_token),
            expires_at=datetime.datetime.now(tz=datetime.UTC)
            + constants.VERIFY_EMAIL_TOKEN_EXPIRATION,
            user_id=u_id,
        )
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                db_token = await self.repository.save(token=db_token)
        except DBAPIError as exc:
            extra = db_error(exc)
            if (
                extra["sqlstate"] == "23505"
                and extra["constraint_name"] == "uq_verify_email_tokens_token_hash"
            ):
                raise VerifyEmailTokenDuplicateError(token_hash=db_token.token_hash) from exc
            if (
                extra["sqlstate"] == "23505"
                and extra["constraint_name"] == "uq_verify_email_tokens_user_id"
            ):
                raise VerifyEmailTokenDuplicateError(u_id=db_token.user_id) from exc
            logger.exception(
                f"error creating verify email token for user with id {u_id!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc

        return GenerateVerifyEmailTokenResult(raw_token=raw_token, db_token=db_token)

    async def __rotate(self, u_id: UUID) -> GenerateVerifyEmailTokenResult:
        """Rotate the verification token associated with a user.

        Args:
            u_id: UUID of the user whose verification token will be replaced.

        Returns:
            The newly generated verification token and its database record.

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
                f"error rotating verify email token for user with id {u_id!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc

    def __check_cooldown(self, created_at: datetime.datetime) -> bool:
        """Check whether the verification-token cooldown has elapsed.

        Args:
            created_at: Timestamp when the token was created.

        Returns:
            True if the configured cooldown has elapsed since ``created_at``.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        return created_at + constants.VERIFY_EMAIL_TOKEN_COOLDOWN <= now

    def __check_expiry(self, expires_at: datetime.datetime) -> bool:
        """Check whether the verification token has expired.

        Args:
            expires_at: Timestamp when the token expires.

        Returns:
            True if ``expires_at`` is earlier than the current UTC time.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        return expires_at < now

    def __calculate_remaining_cooldown(self, created_at: datetime.datetime) -> int:
        """Calculate the remaining verification-email resend cooldown.

        Args:
            created_at: Timestamp when the verification token was created.

        Returns:
            The remaining cooldown in seconds, or zero when it has elapsed.
        """
        now = datetime.datetime.now(tz=datetime.UTC)
        cooldown_end = created_at + constants.VERIFY_EMAIL_TOKEN_COOLDOWN
        remaining = cooldown_end - now
        return max(0, int(remaining.total_seconds()))
