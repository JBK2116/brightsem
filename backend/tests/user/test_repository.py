import uuid

from sqlalchemy import Exists, select
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.user.models import User
lazy from src.user.repository import UserRepository


async def test_save(
    db_session: AsyncSession, user_repository: UserRepository, user_one: User
) -> None:
    """
    Tests saving a user using the UserRepository.
    """
    saved_user = await user_repository.save(user=user_one)

    result = await db_session.scalar(select(Exists(select(User).where(User.id == user_one.id))))
    assert result is True
    assert saved_user.email == user_one.email


async def test_delete_user_by_id(
    db_session: AsyncSession, user_repository: UserRepository, user_one: User, user_two: User
) -> None:
    """
    Tests deleting a user by its ID using the UserRepository.
    """
    user_one = await user_repository.save(user=user_one)
    user_two = await user_repository.save(user=user_two)

    result = await db_session.scalar(select(Exists(select(User).where(User.id == user_one.id))))
    second_result = await db_session.scalar(
        select(Exists(select(User).where(User.id == user_two.id)))
    )
    assert result is True
    assert second_result is True

    await user_repository.delete_by_id(user_id=user_one.id)
    result = await db_session.scalar(select(Exists(select(User).where(User.id == user_one.id))))
    assert result is False

    result = await db_session.scalar(select(Exists(select(User).where(User.id == user_two.id))))
    assert result is True


async def test_get_by_id(user_repository: UserRepository, user_one: User) -> None:
    """
    Tests fetching a user by its ID using the UserRepository.
    """
    user_one = await user_repository.save(user=user_one)
    fetched_user = await user_repository.get_by_id(user_id=user_one.id)
    assert fetched_user is not None
    assert fetched_user.id == user_one.id

    second_fetched_user = await user_repository.get_by_id(user_id=uuid.uuid4())
    assert second_fetched_user is None


async def test_get_by_email(user_repository: UserRepository, user_one: User) -> None:
    """
    Tests fetching a user by its email using the UserRepository.
    """
    user_one = await user_repository.save(user=user_one)
    fetched_user = await user_repository.get_by_email(email=user_one.email)
    assert fetched_user is not None
    assert fetched_user.email == user_one.email

    second_fetched_user = await user_repository.get_by_email(email="random-fake-email")
    assert second_fetched_user is None
