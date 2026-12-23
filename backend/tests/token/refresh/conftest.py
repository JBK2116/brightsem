import datetime

import pytest_asyncio
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.user.models import User


@pytest_asyncio.fixture
async def verified_user_one(db_session: AsyncSession, saved_user_one: User) -> User:
    """
    Marks saved_user_one's email as verified for refresh token tests.
    """
    saved_user_one.email_verified_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()
    return saved_user_one
