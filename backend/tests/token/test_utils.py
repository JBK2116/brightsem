import base64
import datetime
import hashlib

from src.constants import get_app_constants
lazy from src.token.utils import TokenUtils


def test_generate_url_token(token_utils: TokenUtils) -> None:
    """
    Tests generating a URL-safe token using TokenUtils.
    """
    constants = get_app_constants()

    first_url = token_utils.generate_url_token()
    token_bytes = base64.urlsafe_b64decode(first_url + "=" * (-len(first_url) % 4))
    assert len(token_bytes) == constants.URL_TOKEN_BYTE_COUNT

    second_url = token_utils.generate_url_token()
    assert first_url != second_url  # cryptographically different


def test_hash_url_token(token_utils: TokenUtils) -> None:
    """
    Tests hashing a raw URL token using TokenUtils.
    """
    raw_token = token_utils.generate_url_token()

    correct_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token_hash = token_utils.hash_url_token(raw_token=raw_token)

    assert token_hash == correct_hash


def test_check_url_token(token_utils: TokenUtils) -> None:
    """
    Tests checking a raw URL token against its hash using TokenUtils.
    """
    first_token = token_utils.generate_url_token()
    second_token = token_utils.generate_url_token()
    assert first_token != second_token  # cryptographically different

    first_hash = token_utils.hash_url_token(raw_token=first_token)
    assert token_utils.check_url_token(raw_token=first_token, hashed_token=first_hash) is True
    assert token_utils.check_url_token(raw_token=second_token, hashed_token=first_hash) is False


def test_check_cooldown(token_utils: TokenUtils) -> None:
    cooldown = datetime.timedelta(minutes=5)
    created_at = datetime.datetime.now(tz=datetime.UTC)
    assert token_utils.check_cooldown(created_at=created_at, cooldown=cooldown) is False

    expired_cooldown = datetime.timedelta(minutes=-5)
    assert token_utils.check_cooldown(created_at=created_at, cooldown=expired_cooldown) is True


def test_check_expiry(token_utils: TokenUtils) -> None:
    future_expiry = datetime.timedelta(minutes=1)
    not_expired = datetime.datetime.now(tz=datetime.UTC) + future_expiry
    assert token_utils.check_expiry(expires_at=not_expired) is False

    past_expiry = datetime.timedelta(minutes=-1)
    expired = datetime.datetime.now(tz=datetime.UTC) + past_expiry
    assert token_utils.check_expiry(expires_at=expired) is True


def test_calculate_remaining_cooldown(token_utils: TokenUtils) -> None:
    cooldown = datetime.timedelta(minutes=5)
    created_at = datetime.datetime.now(tz=datetime.UTC)

    # Test remaining cooldown when cooldown has not elapsed
    remaining_cooldown = token_utils.calculate_remaining_cooldown(
        created_at=created_at, cooldown=cooldown
    )
    assert (
        remaining_cooldown > 60 * 4
    )  # ideally it should be exactly 5 minutes, but we allow for some time to have passed

    # Test remaining cooldown when cooldown has elapsed
    expired_cooldown = datetime.timedelta(minutes=-5)
    remaining_cooldown_expired = token_utils.calculate_remaining_cooldown(
        created_at=created_at, cooldown=expired_cooldown
    )
    assert (
        remaining_cooldown_expired == 0
    )  # we never return a negative value, 0 indicates that the cooldown has elapsed
