import datetime

from fastapi import status
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.config.database import DatabaseExceptionError
from src.constants import get_app_constants
from src.crypto.service import CryptoService
from src.token.refresh.models import RefreshToken
from src.token.refresh.service import RefreshTokenService
from src.token.utils import get_token_utils
from src.user.models import User
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession

constants = get_app_constants()


async def _create_verified_user_with_password(
    db_session: AsyncSession, email: str, raw_password: str
) -> User:
    user = User(
        email=email,
        password_hash=CryptoService().hash_password(password=raw_password),
        email_verified_at=datetime.datetime.now(tz=datetime.UTC),
    )
    db_session.add(user)
    await db_session.flush()
    return user


async def test_login_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests a successful login returns the user and sets access and refresh cookies.
    """
    email = "johndoe@gmail.com"
    password = "securepassword"  # noqa: S105 This is not a real password, just a test case.
    user = await _create_verified_user_with_password(db_session, email=email, raw_password=password)

    response = await async_client.post(
        url="/api/auth/login", json={"email": email, "password": password}
    )

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["id"] == str(user.id)
    assert body["email"] == email
    assert body["google_sub"] is None

    access_raw = response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME)
    refresh_raw = response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME)
    assert access_raw is not None
    assert refresh_raw is not None

    token = (
        await db_session.execute(select(RefreshToken).where(RefreshToken.user_id == user.id))
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=refresh_raw)


async def test_login_wrong_password(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests that an incorrect password returns a 401 without setting cookies or a token.
    """
    email = "johndoe@gmail.com"
    password = "securepassword"  # noqa: S105 This is not a real password, just a test case.
    wrong_password = "wrongpassword"  # noqa: S105 This is not a real password, just a test case.
    await _create_verified_user_with_password(db_session, email=email, raw_password=password)

    response = await async_client.post(
        url="/api/auth/login", json={"email": email, "password": wrong_password}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"message": "Invalid credentials"}
    assert response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME) is None
    assert response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME) is None

    token_count = await db_session.scalar(select(count()).select_from(RefreshToken))
    assert token_count == 0


async def test_login_user_not_found(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests that an unknown email returns a 401 without setting cookies or a token.
    """
    response = await async_client.post(
        url="/api/auth/login",
        json={"email": "missing@example.com", "password": "securepassword"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"message": "Invalid credentials"}
    assert response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME) is None
    assert response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME) is None

    token_count = await db_session.scalar(select(count()).select_from(RefreshToken))
    assert token_count == 0


async def test_login_user_not_verified(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests that an unverified user returns a 401 without setting cookies or a token.
    """
    email = "johndoe@gmail.com"
    password = "securepassword"  # noqa: S105 This is not a real password, just a test case.
    user = User(email=email, password_hash=CryptoService().hash_password(password=password))
    db_session.add(user)
    await db_session.flush()

    response = await async_client.post(
        url="/api/auth/login", json={"email": email, "password": password}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"message": "Invalid credentials"}
    assert response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME) is None
    assert response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME) is None

    token_count = await db_session.scalar(select(count()).select_from(RefreshToken))
    assert token_count == 0


async def test_login_user_no_password(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests that an OAuth-only user (no password set) returns a 401 without setting a token.
    """
    email = "johndoe@gmail.com"
    user = User(
        email=email,
        google_sub="google-sub-id",
        email_verified_at=datetime.datetime.now(tz=datetime.UTC),
    )
    db_session.add(user)
    await db_session.flush()

    response = await async_client.post(
        url="/api/auth/login",
        json={"email": email, "password": "securepassword"},
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json() == {"message": "Invalid credentials"}
    assert response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME) is None
    assert response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME) is None

    token_count = await db_session.scalar(select(count()).select_from(RefreshToken))
    assert token_count == 0


async def test_login_database_error(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Tests that a database error returns a 500 without setting cookies or a token.
    """
    email = "johndoe@gmail.com"
    password = "securepassword"  # noqa: S105 This is not a real password, just a test case.
    await _create_verified_user_with_password(db_session, email=email, raw_password=password)

    async def failing_generate(self, u_id) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(RefreshTokenService, "generate", failing_generate)

    response = await async_client.post(
        url="/api/auth/login", json={"email": email, "password": password}
    )

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert response.json() == {"message": "Internal Server Error"}
    assert response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME) is None
    assert response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME) is None

    token_count = await db_session.scalar(select(count()).select_from(RefreshToken))
    assert token_count == 0


async def test_login_invalid_email(async_client: AsyncClient) -> None:
    """
    Tests that an invalid email returns a 422 without setting cookies.
    """
    response = await async_client.post(
        url="/api/auth/login",
        json={"email": "not-an-email", "password": "securepassword"},
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "email" in response.json()["errors"]


async def test_login_password_too_short(async_client: AsyncClient) -> None:
    """
    Tests that a too-short password returns a 422 without setting cookies.
    """
    response = await async_client.post(
        url="/api/auth/login", json={"email": "johndoe@gmail.com", "password": "short"}
    )

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert "password" in response.json()["errors"]
