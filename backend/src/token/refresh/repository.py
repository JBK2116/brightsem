lazy from uuid import UUID

from sqlalchemy import delete, select
from src.token.refresh.models import RefreshToken
lazy from sqlalchemy.ext.asyncio import AsyncSession


class RefreshTokenRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save(self, token: RefreshToken) -> RefreshToken:
        """Save a refresh token to the current database session.

        Args:
            token: The refresh token to persist.

        Returns:
            The saved refresh token with generated database state populated.

        Side effects:
            Adds the token to the session and flushes pending changes to the database.
        """
        self.db.add(token)
        await self.db.flush()
        return token

    async def get_by_id(self, token_id: UUID) -> RefreshToken | None:
        """Retrieve a refresh token by its database ID.

        Args:
            token_id: The refresh token's database UUID.

        Returns:
            The matching refresh token, or None when no token exists.
        """
        stmt = select(RefreshToken).where(RefreshToken.id == token_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_id(self, u_id: UUID) -> RefreshToken | None:
        """Retrieve a refresh token by its associated user ID.

        Args:
            u_id: The UUID of the user whose refresh token is being queried.

        Returns:
            The matching refresh token, or None when no token exists.
        """
        stmt = select(RefreshToken).where(RefreshToken.user_id == u_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_token_hash(self, token_hash: str) -> RefreshToken | None:
        """Retrieve a refresh token by its stored hash.

        Args:
            token_hash: The hash of the refresh token.

        Returns:
            The matching refresh token, or None when no token exists.
        """
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_by_user_id(self, u_id: UUID) -> None:
        """Delete the refresh token associated with a user.

        Args:
            u_id: The UUID of the user whose refresh token should be deleted.

        Side effects:
            Executes a database delete and removes the user's refresh token.
        """
        stmt = delete(RefreshToken).where(RefreshToken.user_id == u_id)
        await self.db.execute(stmt)
