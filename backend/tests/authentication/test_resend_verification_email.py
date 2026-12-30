import datetime

from fastapi import status
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.config.database import DatabaseExceptionError
from src.email.exceptions import EmailSendError
from src.token.utils import get_token_utils
from src.token.verify_email.exceptions import VerifyEmailTokenDuplicateError
from src.token.verify_email.models import VerifyEmailToken
from src.token.verify_email.service import VerifyEmailTokenService
from src.user.models import User
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession


async def _create_unverified_user(db_session: AsyncSession, email: str) -> User:
    user = User(email=email)
    db_session.add(user)
    await db_session.flush()
    return user


async def test_resend_verification_email_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_verification_email,
) -> None:
    """
    Tests that resending a verification email creates a token and sends the email.
    """
    email = "johndoe@gmail.com"
    user = await _create_unverified_user(db_session, email=email)
    user_id = user.id

    response = await async_client.post(url="/api/auth/resend", json={"email": email})

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"message": "Verification email resent successfully"}
    mock_verification_email.assert_awaited_once()

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.consumed is False

    call_kwargs = mock_verification_email.await_args.kwargs
    assert call_kwargs["recipient"] == email
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=call_kwargs["raw_token"])
    assert call_kwargs["expires_at"] > datetime.datetime.now(tz=datetime.UTC)


async def test_resend_verification_email_rotates_after_cooldown(
    async_client: AsyncClient,
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    mock_verification_email,
) -> None:
    """
    Tests that a token is rotated and emailed once the resend cooldown has elapsed.
    """
    email = "johndoe@gmail.com"
    user = await _create_unverified_user(db_session, email=email)
    user_id = user.id
    old_result = await verify_email_service.generate(u_id=user_id)
    old_token_hash = old_result.db_token.token_hash
    old_result.db_token.created_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(
        minutes=10
    )
    await db_session.flush()

    response = await async_client.post(url="/api/auth/resend", json={"email": email})

    assert response.status_code == status.HTTP_200_OK
    mock_verification_email.assert_awaited_once()

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash != old_token_hash
    assert token.consumed is False
    call_kwargs = mock_verification_email.await_args.kwargs
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=call_kwargs["raw_token"])

    token_count = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert token_count == 1


async def test_resend_verification_email_cooldown(
    async_client: AsyncClient,
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    mock_verification_email,
) -> None:
    """
    Tests that resending within the cooldown returns a 400 error without sending an email.
    """
    email = "johndoe@gmail.com"
    user = await _create_unverified_user(db_session, email=email)
    user_id = user.id
    result = await verify_email_service.generate(u_id=user_id)
    original_token_hash = result.db_token.token_hash
    result.db_token.created_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()

    response = await async_client.post(url="/api/auth/resend", json={"email": email})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to resend verification email"}
    mock_verification_email.assert_not_awaited()

    token = (
        await db_session.execute(
            select(VerifyEmailToken).where(VerifyEmailToken.user_id == user_id)
        )
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash == original_token_hash


async def test_resend_verification_email_user_already_verified(
    async_client: AsyncClient,
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    mock_verification_email,
) -> None:
    """
    Tests that resending for an already-verified user returns a 400 error.
    """
    email = "johndoe@gmail.com"
    user = await _create_unverified_user(db_session, email=email)
    user_id = user.id
    await verify_email_service.generate(u_id=user_id)
    user.email_verified_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()

    response = await async_client.post(url="/api/auth/resend", json={"email": email})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to resend verification email"}
    mock_verification_email.assert_not_awaited()

    token_count = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert token_count == 1


async def test_resend_verification_email_user_not_found(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_verification_email,
) -> None:
    """
    Tests that resending for an unknown email returns a 400 error without sending an email.
    """
    response = await async_client.post(
        url="/api/auth/resend", json={"email": "missing@example.com"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to resend verification email"}
    mock_verification_email.assert_not_awaited()

    token_count = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert token_count == 0


async def test_resend_verification_email_duplicate_token(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    mock_verification_email,
) -> None:
    """
    Tests that a duplicate verification token error is translated to a 400 response.
    """

    async def failing_generate_resend(self, email: str) -> None:
        raise VerifyEmailTokenDuplicateError()

    monkeypatch.setattr(VerifyEmailTokenService, "generate_resend", failing_generate_resend)

    response = await async_client.post(url="/api/auth/resend", json={"email": "johndoe@gmail.com"})

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert response.json() == {"message": "Failed to resend verification email"}
    mock_verification_email.assert_not_awaited()


async def test_resend_verification_email_database_error(
    async_client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    mock_verification_email,
) -> None:
    """
    Tests that a database error returns a 500 response.
    """

    async def failing_generate_resend(self, email: str) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(VerifyEmailTokenService, "generate_resend", failing_generate_resend)

    response = await async_client.post(url="/api/auth/resend", json={"email": "johndoe@gmail.com"})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}
    mock_verification_email.assert_not_awaited()


async def test_resend_verification_email_invalid_email(
    async_client: AsyncClient,
    mock_verification_email,
) -> None:
    """
    Tests that an invalid email returns a 422 error without sending an email.
    """
    response = await async_client.post(url="/api/auth/resend", json={"email": "not-an-email"})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "email" in response.json()["errors"]
    mock_verification_email.assert_not_awaited()


async def test_resend_verification_email_email_send_failure_rolls_back(
    async_client: AsyncClient,
    db_session: AsyncSession,
    mock_verification_email,
) -> None:
    """
    Tests that an email send failure returns a 500 error and rolls back token creation.
    """
    email = "johndoe@gmail.com"
    await _create_unverified_user(db_session, email=email)
    mock_verification_email.side_effect = EmailSendError(recipient=email)

    response = await async_client.post(url="/api/auth/resend", json={"email": email})

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}
    mock_verification_email.assert_awaited_once()

    token_count = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert token_count == 0
