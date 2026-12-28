import datetime
import logging
lazy from uuid import UUID

from sqlalchemy import update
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
from src.user.exceptions import UserNotFoundError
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
        """Validate and atomically consume a raw verification token.

        Claims the token with a single conditional update that matches only an
        unconsumed, unexpired token, within a single transaction. If no row is
        claimed, looks up the token to determine why it was invalid.

        Args:
            raw_token: The raw verification token to validate.

        Returns:
            The validated VerifyEmailToken

        Raises:
            VerifyEmailTokenInvalidError: If no matching token exists, the
                token has expired, it was already consumed, or it could not be
                consumed.
            DatabaseExceptionError: If the database operation fails.
        """
        hashed = self.utils.hash_url_token(raw_token=raw_token)
        stmt = (
            update(VerifyEmailToken)
            .where(
                VerifyEmailToken.token_hash == hashed,
                VerifyEmailToken.consumed == False,  # noqa: E712
                VerifyEmailToken.expires_at > datetime.datetime.now(tz=datetime.UTC),
            )
            .values(consumed=True)
            .returning(VerifyEmailToken)
        )
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                token = (await self.db.execute(stmt)).scalar_one_or_none()
                if token is None:
                    existing = await self.repository.get_by_token_hash(token_hash=hashed)
                    if existing is None:
                        raise VerifyEmailTokenInvalidError(reason="token not found")
                    if self.utils.check_expiry(expires_at=existing.expires_at):
                        raise VerifyEmailTokenInvalidError(reason="token has expired")
                    if existing.consumed:
                        raise VerifyEmailTokenInvalidError(reason="token already consumed")
                    raise VerifyEmailTokenInvalidError(reason="token could not be consumed")
                return token
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                f"error validating verify email token with hash {hashed!s}", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc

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

        if not self.utils.check_cooldown(
            created_at=existing.created_at, cooldown=constants.VERIFY_EMAIL_TOKEN_COOLDOWN
        ):
            raise VerifyEmailTokenCooldownError(
                cooldown_seconds=self.utils.calculate_remaining_cooldown(
                    created_at=existing.created_at,
                    cooldown=constants.VERIFY_EMAIL_TOKEN_COOLDOWN,
                )
            )

        return await self.__rotate(u_id=u_id)

    async def generate_resend(self, email: str) -> GenerateVerifyEmailTokenResult:
        """Generate a verification token for the user with the given email.

        Looks up the user by email, then delegates token creation or rotation
        to :meth:`generate`. Does not send the verification email itself.

        Args:
            email: The email address of the user requesting a new token.

        Returns:
            The generated verification token and its database record.

        Raises:
            UserNotFoundError: If no user with the given email exists.
            VerifyEmailTokenCooldownError: If an existing token is still within
                the resend cooldown.
            UserAlreadyVerifiedError: If the user's email is already verified.
            VerifyEmailTokenDuplicateError: If a token already exists for the
                user.
            DatabaseExceptionError: If the user lookup or token generation
                fails due to a database error.
        """
        try:
            user = await self.user_repository.get_by_email(email=email)
            if user is None:
                raise UserNotFoundError
            return await self.generate(u_id=user.id)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(
                "error looking up user by email for resend verification", extra={**extra}
            )
            raise DatabaseExceptionError(exc) from exc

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
                raise VerifyEmailTokenDuplicateError(u_id=u_id) from exc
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
