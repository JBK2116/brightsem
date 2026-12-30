import datetime
import logging

from src.authentication.exceptions import ResendVerificationEmailError
from src.constants import get_app_constants
from src.crypto.service import CryptoService
from src.email.exceptions import EmailSendError
from src.email.service import EmailService
from src.token.access.service import AccessTokenService
from src.token.exceptions import InvalidJWTError
from src.token.refresh.service import RefreshTokenService
from src.token.reset_password.exceptions import (
    ResetPasswordTokenCooldownError,
)
from src.token.reset_password.service import ResetPasswordTokenService
from src.token.verify_email.exceptions import (
    UserAlreadyVerifiedError,
    VerifyEmailTokenCooldownError,
    VerifyEmailTokenDuplicateError,
    VerifyEmailTokenInvalidError,
)
from src.token.verify_email.service import VerifyEmailTokenService
from src.user.exceptions import (
    UserAlreadyExistsError,
    UserInvalidCredentialsError,
    UserNoPasswordError,
    UserNotFoundError,
    UserNotVerifiedError,
)
from src.user.schemas import UserResponse
from src.user.service import UserService
lazy from fastapi import Request, Response
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.authentication.schemas.login import LoginRequest
lazy from src.authentication.schemas.reset_password import ResetPasswordRequest
lazy from src.authentication.schemas.signup import SignupRequest
lazy from src.authentication.schemas.token import AccessClaims

logger = logging.getLogger(__name__)

constants = get_app_constants()


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_service = UserService(db)
        self.crypto_service = CryptoService()
        self.refresh_service = RefreshTokenService(db)
        self.reset_service = ResetPasswordTokenService(db)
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

    async def resend_verification_email(self, email: str) -> None:
        """Resend a verification email to an existing user by email address.

        Generates or rotates the user's verification token and sends the
        verification email, all within a single database transaction that is
        rolled back if any step fails.

        Args:
            email: The email address of the user to send the verification email to.

        Raises:
            ResendVerificationEmailError: If the user does not exist, is already
                verified, is within the resend cooldown, or a duplicate
                verification token exists.
            DatabaseExceptionError: If a database operation fails.
            EmailSendError: If the verification email fails to send.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                tokens = await self.verify_service.generate_resend(email=email)
                expires_at = (
                    datetime.datetime.now(tz=datetime.UTC) + constants.VERIFY_EMAIL_TOKEN_EXPIRATION
                )
                _ = await self.email_service.send_verification_email(
                    recipient=email, raw_token=tokens.raw_token, expires_at=expires_at
                )
        except UserNotFoundError as exc:
            raise ResendVerificationEmailError(email=email, message="User not found") from exc
        except UserAlreadyVerifiedError as exc:
            raise ResendVerificationEmailError(
                email=email, message="User already verified"
            ) from exc
        except VerifyEmailTokenCooldownError as exc:
            raise ResendVerificationEmailError(
                email=email, message="Verification token cooldown"
            ) from exc
        except VerifyEmailTokenDuplicateError as exc:
            raise ResendVerificationEmailError(
                email=email, message="Verification token already exists"
            ) from exc  # this realistically should never happen, but we handle it anyway

    async def forgot_password(self, email: str) -> None:
        """Send a password reset email to the user with the given email address.

        Verifies the user exists and has a verified email address, generates a
        reset token, and sends the reset email, all within a single database
        transaction that is rolled back if any step fails.

        Args:
            email: The email address of the user requesting the password reset.

        Raises:
            ResendVerificationEmailError: If the user does not exist, their
                email address is not verified, a reset token was recently
                generated (cooldown), or the reset email fails to send.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user_id = await self.user_service.verify_reset(email=email)
                token = await self.reset_service.generate(u_id=user_id)
                expires_at = (
                    datetime.datetime.now(tz=datetime.UTC)
                    + constants.RESET_PASSWORD_TOKEN_EXPIRATION
                )
                await self.email_service.send_reset_password_email(
                    recipient=email, raw_token=token.raw_token, expires_at=expires_at
                )
        except UserNotFoundError as exc:
            raise ResendVerificationEmailError(email=email, message="user not found") from exc
        except UserNotVerifiedError as exc:
            raise ResendVerificationEmailError(email=email, message="user not verified") from exc
        except ResetPasswordTokenCooldownError as exc:
            raise ResendVerificationEmailError(
                email=email, message="reset password token cooldown"
            ) from exc
        except EmailSendError as exc:
            raise ResendVerificationEmailError(email=email, message="email send error") from exc

    async def login(self, response: Response, payload: LoginRequest) -> UserResponse:
        """Authenticate a user and attach access and refresh tokens as cookies.

        Verifies the user's credentials, generates a new access and refresh
        token, attaches both to the response as HttpOnly cookies, and returns
        the user, all within a single database transaction that is rolled back
        if any step fails.

        Args:
            response: The FastAPI response object the tokens are attached to.
            payload: The login request containing the email and password.

        Returns:
            The authenticated user's serialized response.

        Raises:
            UserInvalidCredentialsError: If the user does not exist, their email
                address is not verified, they have no password set, or the
                password does not match.
            ValueError: If the email or password is empty.
            DatabaseExceptionError: If persisting the refresh token fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_service.verify_credentials(
                    email=payload.email, raw_password=payload.password
                )
                refresh_token = await self.refresh_service.generate(u_id=user.id)
                access_token = self.access_service.generate(u_id=user.id)
                self.refresh_service.attach(response=response, raw_token=refresh_token)
                self.access_service.attach(response=response, raw_token=access_token)
                return UserResponse.model_validate(user)
        except UserNotFoundError as exc:
            raise UserInvalidCredentialsError(email=payload.email) from exc
        except UserNotVerifiedError as exc:
            raise UserInvalidCredentialsError(email=payload.email) from exc
        except UserNoPasswordError as exc:
            raise UserInvalidCredentialsError(email=payload.email) from exc

    async def reset_password(self, payload: ResetPasswordRequest, raw_token: str) -> None:
        """Reset a user's password using a raw reset token.

        Validates the reset token and, if valid, updates the user's password,
        all within a single database transaction that is rolled back if any
        step fails.

        Args:
            payload: The reset request containing the new password.
            raw_token: The raw reset token from the reset link.

        Raises:
            ResetPasswordTokenInvalidError: If the token does not exist, has
                expired, or was already consumed.
            DatabaseExceptionError: If a database operation fails.
        """
        async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
            token = await self.reset_service.validate(raw_token=raw_token)
            _ = await self.user_service.update_password(
                u_id=token.user_id, raw_password=payload.password
            )
            return

    async def logout(self, request: Request, response: Response) -> None:
        """Log a user out by revoking their refresh token and clearing cookies.

        Reads the refresh token from the request cookies. If the token is valid,
        the stored refresh token is deleted and both cookies are detached from
        the response. Expired tokens are accepted so a user can log out after
        their session has expired. If the token is missing or invalid, the
        cookies are still detached, so the client is always logged out.

        Args:
            request: The incoming request carrying the refresh token cookie.
            response: The FastAPI response object the cookies are detached from.

        Raises:
            DatabaseExceptionError: If deleting the refresh token fails.
        """
        raw_token = request.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME)
        if raw_token is None:
            self.__detach(response=response)
            return
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                claims = await self.refresh_service.validate_no_expiry(raw_token=raw_token)
                await self.refresh_service.clear(u_id=claims.sub)
        except InvalidJWTError:
            pass
        finally:
            self.__detach(response=response)

    async def refresh(self, request: Request, response: Response) -> None:
        """Refresh a user's access and refresh tokens.

        Validates the stored refresh token and, if valid, rotates it and issues
        a new access token, attaching both to the response as HttpOnly cookies.
        Rotating the refresh token invalidates the previous one.

        Args:
            request: The incoming request carrying the refresh token cookie.
            response: The FastAPI response object the new tokens are attached to.

        Raises:
            InvalidJWTError: If the refresh token is missing, invalid, expired,
                or belongs to a missing or unverified user.
            DatabaseExceptionError: If persisting the new refresh token fails.
        """
        raw_token = request.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME)
        if raw_token is None:
            raise InvalidJWTError(reason="missing refresh token")
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                claims = await self.refresh_service.validate(raw_token=raw_token)
                new_refresh_token = await self.refresh_service.generate(u_id=claims.sub)
                new_access_token = self.access_service.generate(u_id=claims.sub)
                self.refresh_service.attach(response=response, raw_token=new_refresh_token)
                self.access_service.attach(response=response, raw_token=new_access_token)
        except UserNotFoundError as exc:
            raise InvalidJWTError(reason="user not found") from exc
        except UserNotVerifiedError as exc:
            raise InvalidJWTError(reason="user not verified") from exc

    async def me(self, claims: AccessClaims) -> UserResponse:
        """
        Return the authenticated user matching the access token claims.

        Args:
            claims: The validated access token claims identifying the user.

        Returns:
            The authenticated user's serialized response.

        Raises:
            InvalidJWTError: If no user exists with the token's subject ID.
            DatabaseExceptionError: If the database operation fails.
        """
        try:
            async with self.db.begin_nested() if self.db.in_transaction() else self.db.begin():
                user = await self.user_service.get_me(u_id=claims.sub)
                return UserResponse.model_validate(user)
        except UserNotFoundError as exc:
            raise InvalidJWTError(reason="user not found") from exc

    def __detach(self, response: Response) -> None:
        """
        Helper function to detach both the refresh and access tokens from the response.
        """
        self.refresh_service.detach(response=response)
        self.access_service.detach(response=response)
