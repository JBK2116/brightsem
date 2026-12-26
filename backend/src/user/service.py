import datetime
import logging

from sqlalchemy.exc import DBAPIError
from src.config.database import DatabaseExceptionError, db_error
from src.crypto.service import CryptoService
from src.user.exceptions import (
    UserAlreadyExistsError,
    UserInvalidCredentialsError,
    UserNotFoundError,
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
            ValueError: If email or raw_password is empty, or if the user has no
                password set.
            UserInvalidCredentialsError: If the password does not match.
        """
        if not email or not raw_password:
            raise ValueError("email and password must be provided for credential verification")
        user = await self.user_repository.get_by_email(email=email)
        if user is None:
            raise UserNotFoundError(email=email)
        if not user.password_hash:
            raise ValueError(f"user with email {email} has no password set")
        if not self.crypto_service.check_password(
            raw_password=raw_password, hashed_password=user.password_hash
        ):
            raise UserInvalidCredentialsError(email=email)
        return user
