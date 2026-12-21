lazy from uuid import UUID

from sqlalchemy import select
from src.token.verify_email.models import VerifyEmailToken
lazy from sqlalchemy.ext.asyncio import AsyncSession


class VerifyEmailRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_token_hash(self, token_hash: str) -> VerifyEmailToken | None:
        """
        Retrieves a VerifyEmailToken instance by its token hash.

        Args:
            token_hash: The hash of the token to retrieve.

        Returns:
            The VerifyEmailToken instance if found, otherwise None.
        """
        stmt = select(VerifyEmailToken).where(VerifyEmailToken.token_hash == token_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, u_id: UUID) -> VerifyEmailToken | None:
        """
        Retrieves a VerifyEmailToken instance by its associated user ID.

        Args:
            u_id: The ID of the user whose token to retrieve.

        Returns:
            The VerifyEmailToken instance if found, otherwise None.
        """
        stmt = select(VerifyEmailToken).where(VerifyEmailToken.user_id == u_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, token: VerifyEmailToken) -> VerifyEmailToken:
        """
        Saves a VerifyEmailToken instance to the database.

        Args:
            token: The VerifyEmailToken instance to save.
        """
        self.db.add(token)
        await self.db.flush()
        return token

    async def delete_by_user_id(self, u_id: UUID) -> None:
        """
        Deletes a VerifyEmailToken instance by its associated user ID.

        Args:
            u_id: The ID of the user whose token to delete.
        """
        stmt = select(VerifyEmailToken).where(VerifyEmailToken.user_id == u_id)
        result = await self.db.execute(stmt)
        token = result.scalar_one_or_none()
        if token:
            await self.db.delete(token)
