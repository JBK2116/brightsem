import datetime
import logging
lazy from uuid import UUID

from sqlalchemy import update
from sqlalchemy.exc import DBAPIError
from src.config.database import DatabaseExceptionError, db_error
from src.crypto.service import CryptoService
from src.user.exceptions import (
    UserAlreadyExistsError,
    UserInvalidCredentialsError,
    UserNoPasswordError,
    UserNotFoundError,
    UserNotVerifiedError,
)
from src.user.models import User
from src.user.repository import UserRepository
lazy from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repository = UserRepository(db)
        self.crypto_service = CryptoService()

    async def create_email_user(self, email: str, raw_password: str) -> User:
        """
        Creates a user with the given email and password.

        Args:
            email: The user's email address.
            raw_password: The user's password in plain text.

        Returns:
            The created User instance.

        Raises:
            ValueError: If email or raw_password is empty.
            UserAlreadyExistsError: If a user with the given email already exists.
            DatabaseExceptionError: If the database operation fails.
        """
        if not email or not raw_password:
            raise ValueError("email and password must be provided for user creation")

        hashed = self.crypto_service.hash_password(password=raw_password)
        user = User(email=email, password_hash=hashed)
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_repository.save(user)
        except DBAPIError as exc:
            extra = db_error(exc)
            if extra["sqlstate"] == "23505" and extra["constraint_name"] == "uq_users_email":
                raise UserAlreadyExistsError(email=email) from exc
            logger.exception(f"error creating user with email {email}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc
        return user

    async def create_google_user(self, email: str, google_sub: str) -> User:
        """
        Creates a user with the given email and Google subject identifier.

        Args:
            email: The user's email address.
            google_sub: The Google subject identifier (``sub`` claim).

        Returns:
            The created User instance.

        Raises:
            ValueError: If email or google_sub is empty.
            UserAlreadyExistsError: If a user with the given email or google_sub already exists.
            DatabaseExceptionError: If the database operation fails.
        """
        if not email or not google_sub:
            raise ValueError("email and google_sub must be provided for user creation")

        user = User(
            email=email,
            google_sub=google_sub,
            email_verified_at=datetime.datetime.now(tz=datetime.UTC),
        )
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_repository.save(user)
        except DBAPIError as exc:
            extra = db_error(exc)
            if extra["sqlstate"] == "23505" and extra["constraint_name"] in [
                "uq_users_email",
                "uq_users_google_sub",
            ]:
                raise UserAlreadyExistsError(email=email) from exc
            logger.exception(f"error creating user with email {email}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc
        return user

    async def link_google_user(self, email: str, google_sub: str) -> User:
        """
        Links a Google account to an existing user.

        Args:
            email: The email of the user to link.
            google_sub: The Google subject identifier (``sub`` claim).

        Returns:
            The updated User instance.

        Raises:
            ValueError: If email or google_sub is empty.
            UserNotFoundError: If no user with the given email exists.
            DatabaseExceptionError: If the database operation fails.
        """
        if not email or not google_sub:
            raise ValueError("email and google_sub must be provided for user creation")

        user = await self.user_repository.get_by_email(email=email)
        if user is None:
            raise UserNotFoundError(email=email)
        user.google_sub = google_sub
        user.email_verified_at = datetime.datetime.now(tz=datetime.UTC)
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_repository.save(user)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(f"error linking google user with email {email}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc
        return user

    async def verify_credentials(self, email: str, raw_password: str) -> User:
        """
        Verifies a user's email and password credentials.

        Args:
            email: The user's email address.
            raw_password: The user's password in plain text.

        Returns:
            The authenticated User instance.

        Raises:
            UserNotFoundError: If no user with the given email exists.
            ValueError: If email or raw_password is empty.
            UserNoPasswordError: If the user has no password set.
            UserInvalidCredentialsError: If the password does not match.
        """
        if not email or not raw_password:
            raise ValueError("email and password must be provided for credential verification")
        user = await self.user_repository.get_by_email(email=email)
        if user is None:
            raise UserNotFoundError(email=email)
        if not user.password_hash:
            raise UserNoPasswordError(email=email)
        if not self.crypto_service.check_password(
            raw_password=raw_password, hashed_password=user.password_hash
        ):
            raise UserInvalidCredentialsError(email=email)
        return user

    async def verify_email(self, u_id: UUID) -> User:
        """
        Marks a user's email address as verified.

        If the user's email address is already verified, leaves it unchanged
        and returns the existing user.

        Args:
            u_id: The UUID of the user to mark as verified.

        Returns:
            The User instance with ``email_verified_at`` set, or the existing
            user if their email address was already verified.

        Raises:
            UserNotFoundError: If no user with the given ID exists.
            DatabaseExceptionError: If the database operation fails.
        """
        stmt = (
            update(User)
            .where(User.id == u_id, User.email_verified_at.is_(None))
            .values(email_verified_at=datetime.datetime.now(tz=datetime.UTC))
        ).returning(User)
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = (await self.db.execute(stmt)).scalar_one_or_none()
                if user is None:
                    # either means the user does not exist or is already verified
                    existing = await self.user_repository.get_by_id(user_id=u_id)
                    if not existing:
                        raise UserNotFoundError(u_id=u_id)
                    return existing
                return user
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(f"error verifying email for user with id {u_id}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc

    async def verify_reset(self, email: str) -> UUID:
        """
        Verifies a user exists and has a verified email address, for a password reset.

        Args:
            email: The email address of the user requesting the reset.

        Returns:
            The UUID of the verified user.

        Raises:
            ValueError: If email is empty.
            UserNotFoundError: If no user with the given email exists.
            UserNotVerifiedError: If the user's email address has not been verified.
        """
        if not email:
            raise ValueError("email must be provided for reset verification")
        user = await self.user_repository.get_by_email(email=email)
        if user is None:
            raise UserNotFoundError(email=email)
        if user.email_verified_at is None:
            raise UserNotVerifiedError(email=email)
        return user.id

    async def update_password(self, u_id: UUID, raw_password: str) -> User:
        """
        Updates a user's password.

        Args:
            u_id: The UUID of the user whose password is to be updated.
            raw_password: The new password in plain text.

        Returns:
            The updated User instance.

        Raises:
            ValueError: If raw_password is empty.
            UserNotFoundError: If no user with the given ID exists.
            DatabaseExceptionError: If the database operation fails.
        """
        if not raw_password:
            raise ValueError("password must be provided for password update")
        hashed = self.crypto_service.hash_password(password=raw_password)
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_repository.get_by_id(user_id=u_id)
                if user is None:
                    raise UserNotFoundError(u_id=u_id)
                user.password_hash = hashed
                return await self.user_repository.save(user)
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(f"error updating password for user with id {u_id}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc

    async def get_me(self, u_id: UUID) -> User:
        """
        Retrieves a user by ID.

        Args:
            u_id: The UUID of the user to retrieve.

        Returns:
            The retrieved User instance.

        Raises:
            UserNotFoundError: If no user with the given ID exists.
            DatabaseExceptionError: If the database operation fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_repository.get_by_id(user_id=u_id)
                if user is None:
                    raise UserNotFoundError(u_id=u_id)
                return user
        except DBAPIError as exc:
            extra = db_error(exc)
            logger.exception(f"error retrieving user with id {u_id}", extra={**extra})
            raise DatabaseExceptionError(exc) from exc
