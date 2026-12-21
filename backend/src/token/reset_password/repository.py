lazy from uuid import UUID

from sqlalchemy import select
from src.token.reset_password.models import ResetPasswordToken
lazy from sqlalchemy.ext.asyncio import AsyncSession


class ResetPasswordRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_token_hash(self, token_hash: str) -> ResetPasswordToken | None:
        """
        Retrieves a ResetPasswordToken instance by its token hash.

        Args:
            token_hash: The hash of the token to retrieve.

        Returns:
            The ResetPasswordToken instance if found, otherwise None.
        """
        stmt = select(ResetPasswordToken).where(ResetPasswordToken.token_hash == token_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, u_id: UUID) -> ResetPasswordToken | None:
        """
        Retrieves a ResetPasswordToken instance by its associated user ID.

        Args:
            u_id: The ID of the user whose token to retrieve.

        Returns:
            The ResetPasswordToken instance if found, otherwise None.
        """
        stmt = select(ResetPasswordToken).where(ResetPasswordToken.user_id == u_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def save(self, token: ResetPasswordToken) -> ResetPasswordToken:
        """
        Saves a ResetPasswordToken instance to the database.

        Args:
            token: The ResetPasswordToken instance to save.

        Returns:
            The saved ResetPasswordToken instance.
        """
        self.db.add(token)
        await self.db.flush()
        return token

    async def delete_by_user_id(self, u_id: UUID) -> None:
        """
        Deletes a ResetPasswordToken instance by its associated user ID.

        Args:
            u_id: The ID of the user whose token to delete.
        """
        stmt = select(ResetPasswordToken).where(ResetPasswordToken.user_id == u_id)
        result = await self.db.execute(stmt)
        token = result.scalar_one_or_none()
        if token:
            await self.db.delete(token)
