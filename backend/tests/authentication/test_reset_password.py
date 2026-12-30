import datetime

from fastapi import status
from sqlalchemy import select
from src.config.database import DatabaseExceptionError
from src.crypto.service import CryptoService
from src.token.reset_password.models import ResetPasswordToken
from src.token.reset_password.service import ResetPasswordTokenService
from src.token.utils import get_token_utils
from src.user.models import User
from src.user.service import UserService
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession


async def test_reset_password_success(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests a successful password reset flow.
    """
    raw_token = (
        await ResetPasswordTokenService(db_session).generate(u_id=saved_user_one.id)
    ).raw_token

    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": raw_token},
        json={"password": "newpassword1", "confirm_password": "newpassword1"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Password reset successfully"}

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is True

    user = (
        await db_session.execute(select(User).where(User.id == saved_user_one.id))
    ).scalar_one_or_none()
    assert user is not None
    password_hash = user.password_hash
    assert password_hash is not None
    assert (
        CryptoService().check_password(
            raw_password="newpassword1",  # noqa: S106 This is not a real password
            hashed_password=password_hash,
        )
        is True
    )


async def test_reset_password_missing_token(async_client: AsyncClient) -> None:
    """
    Tests that a request without a reset token returns a 422 error.
    """
    response = await async_client.post(
        url="/api/auth/reset-password",
        json={"password": "newpassword1", "confirm_password": "newpassword1"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "token" in response.json()["errors"]


async def test_reset_password_invalid_token(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests that an unknown reset token returns a 400 error and leaves the password unchanged.
    """
    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": "invalid-token"},
        json={"password": "newpassword1", "confirm_password": "newpassword1"},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Invalid reset token"}

    user = (
        await db_session.execute(select(User).where(User.id == saved_user_one.id))
    ).scalar_one_or_none()
    assert user is not None
    assert user.password_hash is None


async def test_reset_password_expired_token(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests that an expired reset token returns a 400 error and stays unconsumed.
    """
    token_utils = get_token_utils()
    raw_token = token_utils.generate_url_token()
    token = ResetPasswordToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5),
        user_id=saved_user_one.id,
    )
    db_session.add(token)
    await db_session.flush()

    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": raw_token},
        json={"password": "newpassword1", "confirm_password": "newpassword1"},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Invalid reset token"}

    await db_session.refresh(token)
    assert token.consumed is False

    user = (
        await db_session.execute(select(User).where(User.id == saved_user_one.id))
    ).scalar_one_or_none()
    assert user is not None
    assert user.password_hash is None


async def test_reset_password_reused_token(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests that reusing a reset token returns a 400 error.
    """
    raw_token = (
        await ResetPasswordTokenService(db_session).generate(u_id=saved_user_one.id)
    ).raw_token

    body = {"password": "newpassword1", "confirm_password": "newpassword1"}
    first_response = await async_client.post(
        url="/api/auth/reset-password", params={"token": raw_token}, json=body
    )
    assert first_response.status_code == status.HTTP_200_OK

    second_response = await async_client.post(
        url="/api/auth/reset-password", params={"token": raw_token}, json=body
    )
    assert second_response.status_code == status.HTTP_400_BAD_REQUEST
    assert second_response.json() == {"message": "Invalid reset token"}

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is True


async def test_reset_password_mismatched_passwords(async_client: AsyncClient) -> None:
    """
    Tests that mismatched passwords return a 422 error.
    """
    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": "some-token"},
        json={"password": "newpassword1", "confirm_password": "differentpassword1"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "errors" in response.json()


async def test_reset_password_password_too_short(async_client: AsyncClient) -> None:
    """
    Tests that a password shorter than the minimum length returns a 422 error.
    """
    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": "some-token"},
        json={"password": "short", "confirm_password": "short"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "password" in response.json()["errors"]


async def test_reset_password_database_error_rolls_back(
    async_client: AsyncClient,
    db_session: AsyncSession,
    saved_user_one: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Tests that a database failure during the password update returns a 500 and rolls back
    token consumption.
    """
    raw_token = (
        await ResetPasswordTokenService(db_session).generate(u_id=saved_user_one.id)
    ).raw_token

    async def failing_update_password(self, u_id, raw_password) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(UserService, "update_password", failing_update_password)

    response = await async_client.post(
        url="/api/auth/reset-password",
        params={"token": raw_token},
        json={"password": "newpassword1", "confirm_password": "newpassword1"},
    )

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}

    token = (
        await db_session.execute(
            select(ResetPasswordToken).where(ResetPasswordToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is False

    user = (
        await db_session.execute(select(User).where(User.id == saved_user_one.id))
    ).scalar_one_or_none()
    assert user is not None
    assert user.password_hash is None
