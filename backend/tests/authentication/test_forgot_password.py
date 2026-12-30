import datetime

from fastapi import status
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.config.database import DatabaseExceptionError
from src.email.exceptions import EmailSendError
from src.token.reset_password.models import ResetPasswordToken
from src.token.reset_password.service import ResetPasswordTokenService
from src.token.utils import get_token_utils
from src.user.models import User
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession


async def _create_verified_user(db_session: AsyncSession, email: str) -> User:
    user = User(email=email, email_verified_at=datetime.datetime.now(tz=datetime.UTC))
    db_session.add(user)
    await db_session.flush()
    return user


async def test_forgot_password_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that requesting a password reset creates a token and sends the email.
    """
    email = "johndoe@gmail.com"
    user = await _create_verified_user(db_session, email=email)
    user_id = user.id

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Password reset email sent successfully"}
    mock_reset_password_email.assert_awaited_once()

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is False

    call_kwargs = mock_reset_password_email.await_args.kwargs
    assert call_kwargs["recipient"] == email
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=call_kwargs["raw_token"])
    assert call_kwargs["expires_at"] > datetime.datetime.now(tz=datetime.UTC)


async def test_forgot_password_rotates_after_cooldown(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that a token is rotated and emailed once the reset cooldown has elapsed.
    """
    email = "johndoe@gmail.com"
    user = await _create_verified_user(db_session, email=email)
    user_id = user.id
    old_result = await ResetPasswordTokenService(db_session).generate(u_id=user_id)
    old_token_hash = old_result.db_token.token_hash
    old_result.db_token.created_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(
        minutes=10
    )
    await db_session.flush()

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_200_OK
    mock_reset_password_email.assert_awaited_once()

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash != old_token_hash
    assert token.consumed is False
    call_kwargs = mock_reset_password_email.await_args.kwargs
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=call_kwargs["raw_token"])

    token_count = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert token_count == 1


async def test_forgot_password_cooldown(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that requesting a reset within the cooldown returns a 400 without sending an email.
    """
    email = "johndoe@gmail.com"
    user = await _create_verified_user(db_session, email=email)
    user_id = user.id
    result = await ResetPasswordTokenService(db_session).generate(u_id=user_id)
    original_token_hash = result.db_token.token_hash
    result.db_token.created_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to send password reset email"}
    mock_reset_password_email.assert_not_awaited()

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash == original_token_hash


async def test_forgot_password_user_not_verified(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that requesting a reset for an unverified user returns a 400 without sending an email.
    """
    email = "johndoe@gmail.com"
    user = User(email=email)
    db_session.add(user)
    await db_session.flush()

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to send password reset email"}
    mock_reset_password_email.assert_not_awaited()

    token_count = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert token_count == 0


async def test_forgot_password_user_not_found(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that requesting a reset for an unknown email returns a 400 without sending an email.
    """
    response = await async_client.post(
        url="/api/auth/forgot-password", json={"email": "missing@example.com"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to send password reset email"}
    mock_reset_password_email.assert_not_awaited()

    token_count = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert token_count == 0


async def test_forgot_password_database_error(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    mock_reset_password_email,
) -> None:
    """
    Tests that a database error returns a 500 response without sending an email.
    """
    email = "johndoe@gmail.com"
    await _create_verified_user(db_session, email=email)

    async def failing_generate(self, u_id) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(ResetPasswordTokenService, "generate", failing_generate)

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}
    mock_reset_password_email.assert_not_awaited()


async def test_forgot_password_invalid_email(
    async_client: AsyncClient,
    mock_reset_password_email,
) -> None:
    """
    Tests that an invalid email returns a 422 error without sending an email.
    """
    response = await async_client.post(
        url="/api/auth/forgot-password", json={"email": "not-an-email"}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "email" in response.json()["errors"]
    mock_reset_password_email.assert_not_awaited()


async def test_forgot_password_email_send_failure_rolls_back(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_reset_password_email,
) -> None:
    """
    Tests that an email send failure returns a 400 and rolls back token creation.

    The service translates ``EmailSendError`` into ``ResendVerificationEmailError``,
    so the router responds with 400 rather than 500.
    """
    email = "johndoe@gmail.com"
    await _create_verified_user(db_session, email=email)
    mock_reset_password_email.side_effect = EmailSendError(recipient=email)

    response = await async_client.post(url="/api/auth/forgot-password", json={"email": email})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to send password reset email"}
    mock_reset_password_email.assert_awaited_once()

    token_count = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert token_count == 0
