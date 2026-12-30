import datetime

from fastapi import status
from sqlalchemy import select
from src.config.database import DatabaseExceptionError
from src.token.utils import get_token_utils
from src.token.verify_email.models import VerifyEmailToken
from src.user.service import UserService
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.verify_email.service import VerifyEmailTokenService
lazy from src.user.models import User


async def test_verify_email_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
    saved_user_one: User,
    verify_email_service: VerifyEmailTokenService,
) -> None:
    """
    Tests a successful email verification flow.
    """
    token = await verify_email_service.generate(u_id=saved_user_one.id)

    response = await async_client.post(url=f"/api/auth/verify-email?token={token.raw_token}")
    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Email verified successfully"}

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is True

    user = (
        await db_session.execute(select(User).where(User.id == saved_user_one.id))
    ).scalar_one_or_none()
    assert user is not None
    assert user.email_verified_at is not None


async def test_verify_email_missing_token(async_client: AsyncClient) -> None:
    """
    Tests that a request without a verification token returns a 422 error.
    """
    response = await async_client.post(url="/api/auth/verify-email")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_verify_email_invalid_token(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests that an unknown verification token returns a 400 error and leaves the user unverified.
    """
    response = await async_client.post(
        url="/api/auth/verify-email", params={"token": "invalid-token"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Invalid verification token"}

    await db_session.refresh(saved_user_one)
    assert saved_user_one.email_verified_at is None


async def test_verify_email_expired_token(
    async_client: AsyncClient, db_session: AsyncSession, saved_user_one: User
) -> None:
    """
    Tests that an expired verification token returns a 400 error and stays unconsumed.
    """
    token_utils = get_token_utils()
    raw_token = token_utils.generate_url_token()
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5),
        user_id=saved_user_one.id,
    )
    db_session.add(token)
    await db_session.flush()

    response = await async_client.post(url="/api/auth/verify-email", params={"token": raw_token})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Invalid verification token"}

    await db_session.refresh(token)
    assert token.consumed is False
    await db_session.refresh(saved_user_one)
    assert saved_user_one.email_verified_at is None


async def test_verify_email_reused_token(
    async_client: AsyncClient,
    db_session: AsyncSession,
    saved_user_one: User,
    verify_email_service: VerifyEmailTokenService,
) -> None:
    """
    Tests that reusing a verification token returns a 400 error.
    """
    result = await verify_email_service.generate(u_id=saved_user_one.id)

    first_response = await async_client.post(
        url="/api/auth/verify-email", params={"token": result.raw_token}
    )
    assert first_response.status_code == status.HTTP_200_OK

    second_response = await async_client.post(
        url="/api/auth/verify-email", params={"token": result.raw_token}
    )
    assert second_response.status_code == status.HTTP_400_BAD_REQUEST
    assert second_response.json() == {"message": "Invalid verification token"}

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is True


async def test_verify_email_already_verified_user(
    async_client: AsyncClient,
    db_session: AsyncSession,
    saved_user_one: User,
    verify_email_service: VerifyEmailTokenService,
) -> None:
    """
    Tests that verifying an already-verified user succeeds without changing the timestamp.
    """
    result = await verify_email_service.generate(u_id=saved_user_one.id)
    verified_at = datetime.datetime(2024, 1, 1, tzinfo=datetime.UTC)
    saved_user_one.email_verified_at = verified_at
    await db_session.flush()

    response = await async_client.post(
        url="/api/auth/verify-email", params={"token": result.raw_token}
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Email verified successfully"}

    await db_session.refresh(saved_user_one)
    assert saved_user_one.email_verified_at == verified_at

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == saved_user_one.id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is True


async def test_verify_email_database_error_rolls_back(
    async_client: AsyncClient,
    db_session: AsyncSession,
    saved_user_one: User,
    verify_email_service: VerifyEmailTokenService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Tests that a database failure during user verification returns a 500 error and rolls back
    the token consumption.
    """
    user_id = saved_user_one.id
    result = await verify_email_service.generate(u_id=user_id)

    async def failing_verify_email(self, u_id) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(UserService, "verify_email", failing_verify_email)

    response = await async_client.post(
        url="/api/auth/verify-email", params={"token": result.raw_token}
    )

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is False

    user = (await db_session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    assert user is not None
    assert user.email_verified_at is None
