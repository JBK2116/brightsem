import pytest
from src.user.repository import UserRepository


@pytest.fixture
def user_repository(db_session):
    """
    Yields a UserRepository instance for use in tests.
    """

    return UserRepository(db_session)
