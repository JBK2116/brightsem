lazy from unittest.mock import AsyncMock

from fastapi import status
from sqlalchemy import select
from src.authentication.schemas.signup import SignupRequest
from src.email.exceptions import EmailSendError
from src.token.verify_email.models import VerifyEmailToken
from src.user.models import User
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession


async def test_signup_success(
    async_client: AsyncClient, mock_verification_email: AsyncMock, db_session: AsyncSession
) -> None:
    """
    Tests a successful signup flow.
    """
    body = SignupRequest(email="johndoe@gmail.com", password="securepassword")  # noqa: S106 This is not a real password, just a test case.
    response = await async_client.post(url="/api/auth/signup", json=body.model_dump())

    assert response.status_code == status.HTTP_201_CREATED

    user_stmt = await db_session.execute(select(User).where(User.email == body.email))
    user = user_stmt.scalar_one_or_none()
    assert user is not None

    verify_token_stmt = await db_session.execute(
        select(VerifyEmailToken).where(VerifyEmailToken.user_id == user.id)
    )
    verify = verify_token_stmt.scalar_one_or_none()
    assert verify is not None

    assert mock_verification_email.await_count == 1


async def test_signup_duplicate_email(
    async_client: AsyncClient, mock_verification_email: AsyncMock, db_session: AsyncSession
) -> None:
    """
    Tests that signing up with an email that already exists returns a 409 Conflict status code.
    """
    email = "johndoe@gmail.com"
    password = "securepassword"  # noqa: S105 This is not a real password, just a test case.
    body = SignupRequest(email=email, password=password)

    response = await async_client.post(url="/api/auth/signup", json=body.model_dump())
    assert response.status_code == status.HTTP_201_CREATED

    user_stmt = await db_session.execute(select(User).where(User.email == body.email))
    user = user_stmt.scalar_one_or_none()
    assert user is not None

    verify_token_stmt = await db_session.execute(
        select(VerifyEmailToken).where(VerifyEmailToken.user_id == user.id)
    )
    verify = verify_token_stmt.scalar_one_or_none()
    assert verify is not None

    assert mock_verification_email.await_count == 1

    second_response = await async_client.post(url="/api/auth/signup", json=body.model_dump())
    assert second_response.status_code == status.HTTP_409_CONFLICT

    assert mock_verification_email.await_count == 1  # no additional email is sent


async def test_signup_invalid_email(async_client: AsyncClient) -> None:
    """
    Tests that signing up with an invalid email returns a 422 Unprocessable Entity status code.
    """
    response = await async_client.post(
        url="/api/auth/signup",
        json={"email": "not-an-email", "password": "validpassword123"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "email" in response.json()["errors"]


async def test_signup_password_too_short(async_client: AsyncClient) -> None:
    """
    Tests that signing up with an invalid password returns a 422 Unprocessable Entity status code.
    """
    response = await async_client.post(
        url="/api/auth/signup",
        json={"email": "johndoe@gmail.com", "password": "short"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "password" in response.json()["errors"]


async def test_signup_password_too_long(async_client: AsyncClient) -> None:
    """
    Tests that signing up with an invalid password returns a 422 Unprocessable Entity status code.
    """
    response = await async_client.post(
        url="/api/auth/signup",
        json={"email": "johndoe@gmail.com", "password": "p" * 65},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "password" in response.json()["errors"]


async def test_signup_email_send_failure(
    async_client: AsyncClient, mock_verification_email: AsyncMock, db_session: AsyncSession
) -> None:
    """
    Tests that if sending the verification email fails, the user and token creation is rolled back.
    """
    body = SignupRequest(email="johndoe@gmail.com", password="securepassword")  # noqa: S106 This is not a real password, just a test case.
    mock_verification_email.side_effect = EmailSendError(recipient=body.email)

    response = await async_client.post(url="/api/auth/signup", json=body.model_dump())

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert mock_verification_email.await_count == 1

    # all-or-nothing so a failed email rolls back the user and token creation
    user_stmt = await db_session.execute(select(User).where(User.email == body.email))
    assert user_stmt.scalar_one_or_none() is None

    token_stmt = await db_session.execute(select(VerifyEmailToken))
    assert token_stmt.scalar_one_or_none() is None
