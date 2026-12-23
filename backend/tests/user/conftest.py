import pytest


@pytest.fixture
def user_service(db_session):
    """
    Yields a UserService instance for use in tests.
    """
    from src.user.service import UserService

    return UserService(db_session)
