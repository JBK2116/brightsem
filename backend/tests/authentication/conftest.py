from unittest.mock import AsyncMock

import pytest
from src.authentication.service import AuthService
from src.email.service import EmailService
lazy from sqlalchemy.ext.asyncio import AsyncSession


@pytest.fixture
def mock_verification_email(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """
    Fixture to mock the send_verification_email method of the EmailService class.
    """
    mock = AsyncMock()
    monkeypatch.setattr(target=EmailService, name="send_verification_email", value=mock)
    return mock


@pytest.fixture
def mock_reset_password_email(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """
    Fixture to mock the send_reset_password_email method of the EmailService class.
    """
    mock = AsyncMock()
    monkeypatch.setattr(target=EmailService, name="send_reset_password_email", value=mock)
    return mock


@pytest.fixture
def auth_service(db_session: AsyncSession) -> AuthService:
    """
    Fixture to to provide an instance of the AuthService class with a database session.
    """
    return AuthService(db_session)
