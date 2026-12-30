import datetime
from http.cookies import SimpleCookie
from uuid import uuid4

import jwt
import pytest
from fastapi import Response
from src.config.settings import get_settings
from src.constants import get_app_constants
from src.token.exceptions import InvalidJWTError
lazy from src.token.access.service import AccessTokenService
lazy from src.token.utils import TokenUtils


def test_attach_sets_access_cookie(
    access_token_service: AccessTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests attaching an access token to a response sets the expected cookie.
    """
    constants = get_app_constants()
    settings = get_settings()
    raw_token = token_utils.generate_access_token(u_id=uuid4())
    response = Response()

    access_token_service.attach(response=response, raw_token=raw_token)

    cookie_header = response.headers.get("set-cookie")
    assert cookie_header is not None
    cookie = SimpleCookie(cookie_header)[constants.ACCESS_TOKEN_COOKIE_NAME]
    assert cookie.value == raw_token
    assert cookie["httponly"] is True
    assert bool(cookie["secure"]) is (not settings.IS_DEV)
    assert cookie["samesite"] == "strict"
    assert cookie["path"] == constants.ACCESS_TOKEN_COOKIE_PATH
    assert cookie["max-age"] == str(int(constants.ACCESS_TOKEN_EXPIRATION.total_seconds()))
    assert cookie["expires"]


def test_detach_deletes_access_cookie(access_token_service: AccessTokenService) -> None:
    """
    Tests detaching an access token deletes its cookie.
    """
    constants = get_app_constants()
    settings = get_settings()
    response = Response()

    access_token_service.detach(response=response)

    cookie_header = response.headers.get("set-cookie")
    assert cookie_header is not None
    cookie = SimpleCookie(cookie_header)[constants.ACCESS_TOKEN_COOKIE_NAME]
    assert cookie.value == ""
    assert cookie["max-age"] == "0"
    assert cookie["path"] == constants.ACCESS_TOKEN_COOKIE_PATH
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "strict"
    assert bool(cookie["secure"]) is (not settings.IS_DEV)


def test_validate_returns_claims(
    access_token_service: AccessTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests validating an active access token returns its decoded claims.
    """
    settings = get_settings()
    constants = get_app_constants()
    u_id = uuid4()
    raw_token = token_utils.generate_access_token(u_id=u_id)

    claims = access_token_service.validate(token=raw_token)

    assert claims["sub"] == u_id
    assert claims["type"] == constants.ACCESS_TOKEN_COOKIE_TYPE
    assert claims["iss"] == settings.JWT_ISSUER
    assert claims["exp"] is not None
    assert claims["iat"] is not None
    assert isinstance(claims["jti"], str)
    assert claims["jti"]


def test_validate_raises_invalid_error_for_malformed_token(
    access_token_service: AccessTokenService,
) -> None:
    """
    Tests validating a malformed access token raises an error.
    """
    with pytest.raises(InvalidJWTError):
        access_token_service.validate(token="invalid-token")  # noqa: S106 Not a real token


def test_validate_raises_invalid_error_for_expired_token(
    access_token_service: AccessTokenService,
) -> None:
    """
    Tests validating an expired access token raises an error with PyJWT's reason.
    """
    settings = get_settings()
    expired_at = datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5)
    expired_token = jwt.encode(
        payload={
            "sub": str(uuid4()),
            "iat": expired_at - datetime.timedelta(minutes=15),
            "type": get_app_constants().ACCESS_TOKEN_COOKIE_TYPE,
            "exp": expired_at,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(InvalidJWTError) as exc_info:
        access_token_service.validate(token=expired_token)

    assert exc_info.value.reason == "Signature has expired"


def test_validate_rejects_refresh_token(
    access_token_service: AccessTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests validating a signed refresh token as an access token is rejected.
    """
    refresh_token = token_utils.generate_refresh_token(u_id=uuid4())

    with pytest.raises(InvalidJWTError) as exc_info:
        access_token_service.validate(token=refresh_token)

    assert exc_info.value.reason == "invalid token type claim"


@pytest.mark.parametrize(
    "claim_overrides",
    [
        {"type": "refresh"},
        {"iss": "other-issuer"},
        {"sub": "not-a-uuid"},
    ],
)
def test_validate_rejects_invalid_claims(
    access_token_service: AccessTokenService,
    claim_overrides: dict[str, object],
) -> None:
    """
    Tests validating an access token rejects invalid claims.
    """
    settings = get_settings()
    constants = get_app_constants()
    raw_token = jwt.encode(
        payload={
            "sub": str(uuid4()),
            "iat": datetime.datetime.now(tz=datetime.UTC),
            "type": constants.ACCESS_TOKEN_COOKIE_TYPE,
            "exp": datetime.datetime.now(tz=datetime.UTC) + constants.ACCESS_TOKEN_EXPIRATION,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
            **claim_overrides,
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(InvalidJWTError):
        access_token_service.validate(token=raw_token)


def test_validate_rejects_missing_subject(access_token_service: AccessTokenService) -> None:
    """
    Tests validating an access token without a subject claim raises an error.
    """
    settings = get_settings()
    constants = get_app_constants()
    raw_token = jwt.encode(
        payload={
            "iat": datetime.datetime.now(tz=datetime.UTC),
            "type": constants.ACCESS_TOKEN_COOKIE_TYPE,
            "exp": datetime.datetime.now(tz=datetime.UTC) + constants.ACCESS_TOKEN_EXPIRATION,
            "iss": settings.JWT_ISSUER,
            "jti": str(uuid4()),
        },
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(InvalidJWTError) as exc_info:
        access_token_service.validate(token=raw_token)

    assert exc_info.value.reason == 'Token is missing the "sub" claim'
