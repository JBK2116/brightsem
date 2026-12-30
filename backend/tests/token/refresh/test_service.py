import datetime
import hashlib
from http.cookies import SimpleCookie
from uuid import uuid4

import jwt
import pytest
from fastapi import Response
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.exceptions import InvalidJWTError
from src.token.refresh.models import RefreshToken
from src.user.exceptions import UserNotFoundError, UserNotVerifiedError
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.refresh.repository import RefreshTokenRepository
lazy from src.token.refresh.service import RefreshTokenService
lazy from src.token.utils import TokenUtils
lazy from src.user.models import User


async def test_generate_creates_refresh_token(
    db_session: AsyncSession,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests generating a refresh token for a verified user with no existing token.
    """
    raw_token = await refresh_token_service.generate(u_id=verified_user_one.id)

    assert raw_token
    assert await db_session.scalar(select(count()).select_from(RefreshToken)) == 1

    token = await db_session.scalar(
        select(RefreshToken).where(RefreshToken.user_id == verified_user_one.id)
    )
    assert token is not None
    assert token.user_id == verified_user_one.id
    assert token.token_hash == hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    assert token.expires_at > datetime.datetime.now(tz=datetime.UTC)


async def test_generate_raises_user_not_found(
    db_session: AsyncSession, refresh_token_service: RefreshTokenService
) -> None:
    """
    Tests that generating a refresh token for a missing user raises an error.
    """
    with pytest.raises(UserNotFoundError):
        await refresh_token_service.generate(u_id=uuid4())

    assert await db_session.scalar(select(count()).select_from(RefreshToken)) == 0


async def test_generate_raises_user_not_verified(
    db_session: AsyncSession,
    refresh_token_service: RefreshTokenService,
    saved_user_one: User,
) -> None:
    """
    Tests that generating a refresh token for an unverified user raises an error.
    """
    with pytest.raises(UserNotVerifiedError):
        await refresh_token_service.generate(u_id=saved_user_one.id)

    assert await db_session.scalar(select(count()).select_from(RefreshToken)) == 0


async def test_generate_rotates_existing_token(
    db_session: AsyncSession,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests that generating a refresh token replaces the user's existing token.
    """
    first_token = await refresh_token_service.generate(u_id=verified_user_one.id)
    second_token = await refresh_token_service.generate(u_id=verified_user_one.id)

    assert second_token != first_token
    assert await db_session.scalar(select(count()).select_from(RefreshToken)) == 1

    token = await db_session.scalar(select(RefreshToken))
    assert token is not None
    assert token.token_hash == hashlib.sha256(second_token.encode("utf-8")).hexdigest()

    with pytest.raises(InvalidJWTError):
        await refresh_token_service.validate(raw_token=first_token)

    claims = await refresh_token_service.validate(raw_token=second_token)
    assert claims["sub"] == verified_user_one.id


async def test_validate_returns_claims(
    refresh_token_service: RefreshTokenService, verified_user_one: User
) -> None:
    """
    Tests validating an active refresh token returns its decoded claims.
    """
    settings = get_settings()
    constants = get_app_constants()
    raw_token = await refresh_token_service.generate(u_id=verified_user_one.id)

    claims = await refresh_token_service.validate(raw_token=raw_token)

    assert claims["sub"] == verified_user_one.id
    assert claims["type"] == constants.REFRESH_TOKEN_COOKIE_TYPE
    assert claims["iss"] == settings.JWT_ISSUER
    assert isinstance(claims["jti"], str)


async def test_validate_raises_invalid_error_not_found(
    refresh_token_service: RefreshTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests validating a refresh token that is not stored raises an error.
    """
    with pytest.raises(InvalidJWTError) as exc_info:
        await refresh_token_service.validate(raw_token=token_utils.generate_url_token())

    assert exc_info.value.reason == "token not found"


async def test_validate_raises_invalid_error_expired(
    refresh_token_repository: RefreshTokenRepository,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests validating an expired refresh token raises an error.
    """
    settings = get_settings()
    constants = get_app_constants()
    expired_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5)
    raw_token = jwt.encode(
        payload={
            "sub": str(verified_user_one.id),
            "iat": expired_at - constants.REFRESH_TOKEN_EXPIRATION,
            "type": constants.REFRESH_TOKEN_COOKIE_TYPE,
            "exp": expired_at,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    token = RefreshToken(
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        expires_at=expired_at,
        user_id=verified_user_one.id,
    )
    await refresh_token_repository.save(token=token)

    with pytest.raises(InvalidJWTError) as exc_info:
        await refresh_token_service.validate(raw_token=raw_token)

    assert exc_info.value.reason == "Signature has expired"


async def test_validate_no_expiry_accepts_expired_token(
    refresh_token_repository: RefreshTokenRepository,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests validating an expired refresh token without expiry checking succeeds.
    """
    settings = get_settings()
    constants = get_app_constants()
    expired_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5)
    raw_token = jwt.encode(
        payload={
            "sub": str(verified_user_one.id),
            "iat": expired_at - constants.REFRESH_TOKEN_EXPIRATION,
            "type": constants.REFRESH_TOKEN_COOKIE_TYPE,
            "exp": expired_at,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    token = RefreshToken(
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        expires_at=expired_at,
        user_id=verified_user_one.id,
    )
    await refresh_token_repository.save(token=token)

    claims = await refresh_token_service.validate_no_expiry(raw_token=raw_token)

    assert claims["sub"] == verified_user_one.id


@pytest.mark.parametrize(
    "claim_overrides",
    [
        {"type": "access"},
        {"iss": "other-issuer"},
        {"sub": "not-a-uuid"},
        {"sub": str(uuid4())},
    ],
)
async def test_validate_rejects_invalid_claims(
    refresh_token_repository: RefreshTokenRepository,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
    claim_overrides: dict[str, object],
) -> None:
    """
    Tests that validating a stored refresh token rejects invalid claims.
    """
    settings = get_settings()
    constants = get_app_constants()
    expires_at = datetime.datetime.now(tz=datetime.UTC) + constants.REFRESH_TOKEN_EXPIRATION
    raw_token = jwt.encode(
        payload={
            "sub": str(verified_user_one.id),
            "iat": datetime.datetime.now(tz=datetime.UTC),
            "type": constants.REFRESH_TOKEN_COOKIE_TYPE,
            "exp": expires_at,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
            **claim_overrides,
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    token = RefreshToken(
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        expires_at=expires_at,
        user_id=verified_user_one.id,
    )
    await refresh_token_repository.save(token=token)

    with pytest.raises(InvalidJWTError):
        await refresh_token_service.validate(raw_token=raw_token)


async def test_validate_raises_invalid_error_user_not_verified(
    db_session: AsyncSession,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests that validating a token for a user whose email is no longer verified raises an error.
    """
    raw_token = await refresh_token_service.generate(u_id=verified_user_one.id)
    verified_user_one.email_verified_at = None
    await db_session.flush()

    with pytest.raises(InvalidJWTError) as exc_info:
        await refresh_token_service.validate(raw_token=raw_token)

    assert exc_info.value.reason == "user email not verified"


async def test_clear_removes_active_token(
    db_session: AsyncSession,
    refresh_token_service: RefreshTokenService,
    verified_user_one: User,
) -> None:
    """
    Tests clearing the refresh token for a user makes that token invalid.
    """
    raw_token = await refresh_token_service.generate(u_id=verified_user_one.id)

    await refresh_token_service.clear(u_id=verified_user_one.id)

    assert await db_session.scalar(select(count()).select_from(RefreshToken)) == 0
    with pytest.raises(InvalidJWTError) as exc_info:
        await refresh_token_service.validate(raw_token=raw_token)

    assert exc_info.value.reason == "token not found"


async def test_attach_sets_refresh_cookie(
    refresh_token_service: RefreshTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests attaching a refresh token to a response sets the expected cookie.
    """
    constants = get_app_constants()
    settings = get_settings()
    raw_token = token_utils.generate_url_token()
    response = Response()

    refresh_token_service.attach(response=response, raw_token=raw_token)

    cookie_header = response.headers.get("set-cookie")
    assert cookie_header is not None
    cookie = SimpleCookie(cookie_header)[constants.REFRESH_TOKEN_COOKIE_NAME]
    assert cookie.value == raw_token
    assert cookie["httponly"] is True
    assert bool(cookie["secure"]) is (not settings.IS_DEV)
    assert cookie["samesite"] == "strict"
    assert cookie["path"] == constants.REFRESH_TOKEN_COOKIE_PATH
    assert cookie["max-age"] == str(int(constants.REFRESH_TOKEN_EXPIRATION.total_seconds()))
    assert cookie["expires"]


def test_detach_deletes_refresh_cookie(refresh_token_service: RefreshTokenService) -> None:
    """
    Tests detaching a refresh token deletes its cookie.
    """
    constants = get_app_constants()
    settings = get_settings()
    response = Response()

    refresh_token_service.detach(response=response)

    cookie_header = response.headers.get("set-cookie")
    assert cookie_header is not None
    cookie = SimpleCookie(cookie_header)[constants.REFRESH_TOKEN_COOKIE_NAME]
    assert cookie.value == ""
    assert cookie["max-age"] == "0"
    assert cookie["path"] == constants.REFRESH_TOKEN_COOKIE_PATH
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "strict"
    assert bool(cookie["secure"]) is (not settings.IS_DEV)
