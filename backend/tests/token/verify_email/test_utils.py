import base64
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

    return
