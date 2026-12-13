import pytest
lazy from src.crypto.service import CryptoService


@pytest.fixture(scope="package")
def crypto_service() -> CryptoService:
    return CryptoService()
