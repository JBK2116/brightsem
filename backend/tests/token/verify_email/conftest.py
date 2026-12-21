import datetime

import pytest
from src.constants import get_app_constants
from src.token.verify_email.models import VerifyEmailToken
lazy from src.token.utils import TokenUtils


@pytest.fixture
def valid_verify_email_token(token_utils: TokenUtils) -> tuple[VerifyEmailToken, str]:
    raw_token = token_utils.generate_url_token()
    constants = get_app_constants()
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + constants.VERIFY_EMAIL_TOKEN_EXPIRATION,
        consumed=False,
    )
    return token, raw_token


@pytest.fixture
def valid_verify_email_token_two(token_utils: TokenUtils) -> tuple[VerifyEmailToken, str]:
    raw_token = token_utils.generate_url_token()
    constants = get_app_constants()
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + constants.VERIFY_EMAIL_TOKEN_EXPIRATION,
        consumed=False,
    )
    return token, raw_token


@pytest.fixture
def expired_verify_email_token(token_utils: TokenUtils) -> tuple[VerifyEmailToken, str]:
    raw_token = token_utils.generate_url_token()
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5),
        consumed=False,
    )
    return token, raw_token


@pytest.fixture
def verify_email_token_two():
    return "test_verify_email_token_2"
