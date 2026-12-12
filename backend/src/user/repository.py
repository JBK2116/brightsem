lazy from uuid import UUID

from sqlalchemy import select
from src.user.models import User
lazy from sqlalchemy.ext.asyncio import AsyncSession


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save(self, user: User) -> User:
        """
        Saves a user to the database.

        Args:
            user: The User instance to save.

        Returns:
            The saved User instance.
        """
        self.db.add(user)
        await self.db.flush()
        return user

    async def get_by_id(self, user_id: UUID) -> User | None:
        """
        Fetches a user by its ID.

        Args:
            user_id: The UUID of the user to fetch.

        Returns:
            The matching User, or None if no such user exists.
        """
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        """
        Fetches a user by its email.

        Args:
            email: The email of the user to fetch.

        Returns:
            The matching User, or None if no such user exists.
        """
        stmt = select(User).where(User.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_by_id(self, user_id: UUID) -> None:
        """
        Deletes a user by its ID.

        Args:
            user_id: The UUID of the user to delete.
        """
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()
        if user:
            await self.db.delete(user)
