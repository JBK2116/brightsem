import datetime
from uuid import uuid4

import jwt
from fastapi import status
from sqlalchemy import select
from src.config.database import DatabaseExceptionError
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.refresh.models import RefreshToken
from src.token.refresh.service import RefreshTokenService
from src.token.utils import get_token_utils
from src.user.models import User
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession

constants = get_app_constants()


async def _create_verified_user(db_session: AsyncSession, email: str) -> User:
    """
    Create and flush a verified user.
    """
    user = User(email=email, email_verified_at=datetime.datetime.now(tz=datetime.UTC))
    db_session.add(user)
    await db_session.flush()
    return user


async def test_refresh_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests a successful refresh rotates the refresh token and issues a new access token.
    """
    user = await _create_verified_user(db_session, email="johndoe@gmail.com")
    old_refresh_token = await RefreshTokenService(db_session).generate(u_id=user.id)

    async_client.cookies.set(constants.REFRESH_TOKEN_COOKIE_NAME, old_refresh_token)
    response = await async_client.post(url="/api/auth/refresh")

    assert response.status_code == status.HTTP_200_OK
    new_refresh_token = response.cookies.get(constants.REFRESH_TOKEN_COOKIE_NAME)
    new_access_token = response.cookies.get(constants.ACCESS_TOKEN_COOKIE_NAME)
    assert new_refresh_token is not None
    assert new_access_token is not None
    assert new_refresh_token != old_refresh_token

    token = (
        await db_session.execute(select(RefreshToken).where(RefreshToken.user_id == user.id))
    ).scalar_one_or_none()
    assert token is not None
    assert token.token_hash == get_token_utils().hash_url_token(raw_token=new_refresh_token)


async def test_refresh_without_refresh_cookie(async_client: AsyncClient) -> None:
    """
    Tests refreshing without a refresh token returns a 401.
    """
    response = await async_client.post(url="/api/auth/refresh")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_refresh_with_invalid_refresh_token(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests refreshing with an unstored refresh token returns a 401.
    """
    user = await _create_verified_user(db_session, email="johndoe@gmail.com")
    unknown_refresh_token = get_token_utils().generate_refresh_token(u_id=user.id)

    async_client.cookies.set(constants.REFRESH_TOKEN_COOKIE_NAME, unknown_refresh_token)
    response = await async_client.post(url="/api/auth/refresh")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_refresh_with_expired_refresh_token(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests refreshing with an expired refresh token returns a 401.
    """
    user = await _create_verified_user(db_session, email="johndoe@gmail.com")
    settings = get_settings()
    expired_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5)
    expired_refresh_token = jwt.encode(
        payload={
            "sub": str(user.id),
            "iat": expired_at - constants.REFRESH_TOKEN_EXPIRATION,
            "type": constants.REFRESH_TOKEN_COOKIE_TYPE,
            "exp": expired_at,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    db_session.add(
        RefreshToken(
            token_hash=get_token_utils().hash_url_token(raw_token=expired_refresh_token),
            expires_at=expired_at,
            user_id=user.id,
        )
    )
    await db_session.flush()

    async_client.cookies.set(constants.REFRESH_TOKEN_COOKIE_NAME, expired_refresh_token)
    response = await async_client.post(url="/api/auth/refresh")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_refresh_database_error(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Tests a database error during refresh returns a 500.
    """
    user = await _create_verified_user(db_session, email="johndoe@gmail.com")
    refresh_token = await RefreshTokenService(db_session).generate(u_id=user.id)

    async def failing_generate(self, u_id) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(RefreshTokenService, "generate", failing_generate)

    async_client.cookies.set(constants.REFRESH_TOKEN_COOKIE_NAME, refresh_token)
    response = await async_client.post(url="/api/auth/refresh")

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
