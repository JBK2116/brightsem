import datetime

from fastapi import status
from src.config.database import DatabaseExceptionError
from src.constants import get_app_constants
from src.token.utils import get_token_utils
from src.user.models import User
from src.user.service import UserService
lazy import pytest
lazy from httpx import AsyncClient
lazy from sqlalchemy.ext.asyncio import AsyncSession

constants = get_app_constants()


async def _create_user(db_session: AsyncSession, email: str) -> User:
    """
    Create and flush a user.
    """
    user = User(email=email, email_verified_at=datetime.datetime.now(tz=datetime.UTC))
    db_session.add(user)
    await db_session.flush()
    return user


async def test_me_success(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests a successful request returns the authenticated user's details.
    """
    user = await _create_user(db_session, email="johndoe@gmail.com")
    access_token = get_token_utils().generate_access_token(u_id=user.id)

    async_client.cookies.set(constants.ACCESS_TOKEN_COOKIE_NAME, access_token)
    response = await async_client.post(url="/api/auth/me")

    assert response.status_code == status.HTTP_200_OK
    body = response.json()
    assert body["id"] == str(user.id)
    assert body["email"] == user.email
    assert body["google_sub"] is None


async def test_me_without_access_token(async_client: AsyncClient) -> None:
    """
    Tests requesting the current user without an access token returns a 401.
    """
    response = await async_client.post(url="/api/auth/me")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_me_with_invalid_access_token(async_client: AsyncClient) -> None:
    """
    Tests requesting the current user with an invalid access token returns a 401.
    """
    async_client.cookies.set(constants.ACCESS_TOKEN_COOKIE_NAME, "invalid-access-token")
    response = await async_client.post(url="/api/auth/me")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_me_with_deleted_user(
    async_client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    """
    Tests a valid access token for a deleted user returns a 401.
    """
    user = await _create_user(db_session, email="johndoe@gmail.com")
    access_token = get_token_utils().generate_access_token(u_id=user.id)
    await db_session.delete(user)
    await db_session.flush()

    async_client.cookies.set(constants.ACCESS_TOKEN_COOKIE_NAME, access_token)
    response = await async_client.post(url="/api/auth/me")

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


async def test_me_database_error(
    async_client: AsyncClient,
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Tests a database error while retrieving the current user returns a 500.
    """
    user = await _create_user(db_session, email="johndoe@gmail.com")
    access_token = get_token_utils().generate_access_token(u_id=user.id)

    async def failing_get_me(self, u_id) -> None:
        raise DatabaseExceptionError(Exception("database failed"))

    monkeypatch.setattr(UserService, "get_me", failing_get_me)

    async_client.cookies.set(constants.ACCESS_TOKEN_COOKIE_NAME, access_token)
    response = await async_client.post(url="/api/auth/me")

    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
