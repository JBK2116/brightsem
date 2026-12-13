import pytest
from src.user.repository import UserRepository


@pytest.fixture
def user_repository(db_session):
    """
    Yields a UserRepository instance for use in tests.
    """

    return UserRepository(db_session)


@pytest.fixture
def user_service(db_session):
    """
    Yields a UserService instance for use in tests.
    """
    from src.user.service import UserService

    return UserService(db_session)
