import pytest
lazy from src.crypto.service import CryptoService


def test_hash_password(crypto_service: CryptoService) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        crypto_service.hash_password("")

    password = "my_secure_password"  # noqa: S105 This is not a real password
    hashed = crypto_service.hash_password(password)
    second_password = "my_secure_password"  # noqa: S105 This is not a real password
    second_hashed = crypto_service.hash_password(second_password)

    assert isinstance(hashed, str)
    assert isinstance(second_hashed, str)
    assert hashed.startswith("$2b$")  # bcrypt hash prefix
    assert second_hashed.startswith("$2b$")

    assert hashed != second_hashed  # different salts should produce different hashes


def test_check_password(crypto_service: CryptoService) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        crypto_service.check_password("", "$2b$12$invalidhash")

    with pytest.raises(ValueError):  # noqa: PT011
        crypto_service.check_password("password", "")

    raw_password = "my_secure_password"  # noqa: S105 This is not a real password
    hashed = crypto_service.hash_password(raw_password)

    assert crypto_service.check_password(raw_password, hashed) is True
    assert crypto_service.check_password("wrong_password", hashed) is False
