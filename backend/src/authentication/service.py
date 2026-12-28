import datetime
import logging

from src.constants import get_app_constants
from src.crypto.service import CryptoService
from src.email.service import EmailService
from src.token.access.service import AccessTokenService
from src.token.refresh.service import RefreshTokenService
from src.token.verify_email.exceptions import (
    UserAlreadyVerifiedError,
    VerifyEmailTokenCooldownError,
    VerifyEmailTokenInvalidError,
)
from src.token.verify_email.service import VerifyEmailTokenService
from src.user.exceptions import UserAlreadyExistsError, UserNotFoundError
from src.user.service import UserService
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.authentication.schemas.signup import SignupRequest

logger = logging.getLogger(__name__)

constants = get_app_constants()


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_service = UserService(db)
        self.crypto_service = CryptoService()
        self.refresh_service = RefreshTokenService(db)
        self.access_service = AccessTokenService()
        self.verify_service = VerifyEmailTokenService(db)
        self.email_service = EmailService()

    async def signup(self, body: SignupRequest) -> None:
        """Register a new user and send them a verification email.

        Creates an email/password user, generates an email-verification token,
        and sends the verification email, all within a single database
        transaction that is rolled back if any step fails.

        Args:
            body: The signup request containing the email and password.

        Raises:
            UserAlreadyExistsError: If a user with the given email already
                exists, is already verified, or a verification token was
                recently generated (cooldown). The latter two are translated
                from internal verification-token exceptions.
            DatabaseExceptionError: If a database operation fails.
            EmailSendError: If the verification email fails to send.
            VerifyEmailTokenDuplicateError: If a verification token already
                exists for the user.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_service.create_email_user(
                    email=body.email, raw_password=body.password
                )
                verification_token = await self.verify_service.generate(u_id=user.id)
                expires_at = (
                    datetime.datetime.now(tz=datetime.UTC) + constants.VERIFY_EMAIL_TOKEN_EXPIRATION
                )
                await self.email_service.send_verification_email(
                    recipient=user.email,
                    raw_token=verification_token.raw_token,
                    expires_at=expires_at,
                )
        except VerifyEmailTokenCooldownError as exc:
            raise UserAlreadyExistsError(email=body.email) from exc
        except UserAlreadyVerifiedError as exc:
            raise UserAlreadyExistsError(email=body.email) from exc

    async def verify_email(self, raw_token: str) -> None:
        """Verify a user's email address using a raw verification token.

        Validates and consumes the verification token, then marks the user's
        email as verified. If the email is already verified, the update is
        skipped and the call still succeeds. Both steps run in a single
        transaction that is rolled back if either fails.

        Args:
            raw_token: The raw verification token from the verification link.

        Raises:
            VerifyEmailTokenInvalidError: If the token does not exist, has
                expired, was already consumed, or references a user that no
                longer exists.
            DatabaseExceptionError: If a database operation fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                verified_token = await self.verify_service.validate(raw_token=raw_token)
                if verified_token.user.email_verified_at is None:
                    _ = await self.user_service.verify_email(u_id=verified_token.user_id)
        except UserNotFoundError as exc:
            raise VerifyEmailTokenInvalidError(reason="user not found") from exc
