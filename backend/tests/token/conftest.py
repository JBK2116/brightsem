import pytest
from src.token.access.service import AccessTokenService
from src.token.refresh.repository import RefreshTokenRepository
from src.token.reset_password.repository import ResetPasswordRepository
from src.token.utils import TokenUtils
from src.token.verify_email.repository import VerifyEmailRepository
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.refresh.service import RefreshTokenService
lazy from src.token.reset_password.service import ResetPasswordTokenService
lazy from src.token.verify_email.service import VerifyEmailTokenService


@pytest.fixture
def verify_email_repository(db_session: AsyncSession) -> VerifyEmailRepository:
    return VerifyEmailRepository(db_session)


@pytest.fixture
def verify_email_service(db_session: AsyncSession) -> VerifyEmailTokenService:
    return VerifyEmailTokenService(db_session)


@pytest.fixture
def reset_password_repository(db_session: AsyncSession) -> ResetPasswordRepository:
    return ResetPasswordRepository(db_session)


@pytest.fixture
def reset_password_service(db_session: AsyncSession) -> ResetPasswordTokenService:
    return ResetPasswordTokenService(db_session)


@pytest.fixture
def access_token_service() -> AccessTokenService:
    return AccessTokenService()


@pytest.fixture
def refresh_token_repository(db_session: AsyncSession) -> RefreshTokenRepository:
    return RefreshTokenRepository(db_session)


@pytest.fixture
def refresh_token_service(db_session: AsyncSession) -> RefreshTokenService:
    return RefreshTokenService(db_session)


@pytest.fixture(scope="session")
def token_utils() -> TokenUtils:
    return TokenUtils()
