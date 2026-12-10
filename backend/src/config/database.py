import datetime
from typing import Annotated
lazy from collections.abc import AsyncGenerator, Generator

from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    sessionmaker,
)
from src.config.settings import get_settings

settings = get_settings()

ASYNC_DATABASE_URL = f"postgresql+asyncpg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"
SYNC_DATABASE_URL = f"postgresql+psycopg://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

sync_engine = create_engine(url=SYNC_DATABASE_URL)
SessionLocal = sessionmaker(bind=sync_engine, autoflush=False, autocommit=False)

async_engine = create_async_engine(url=ASYNC_DATABASE_URL)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


def get_db() -> Generator[Session]:
    """
    Yields a synchronous database connection for use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession]:
    """
    Yields an asynchronous database connection for use.
    """
    db = AsyncSessionLocal()
    try:
        yield db
    finally:
        await db.close()


SyncSessionDep = Annotated[Session, Depends(get_db)]
AsyncSessionDep = Annotated[AsyncSession, Depends(get_async_db)]


class BaseModel(DeclarativeBase):
    """
    Base model class for all SQLAlchemy models in the application.
    """

    created_at: Mapped[datetime.datetime] = mapped_column(
        default=datetime.datetime.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        default=datetime.datetime.now(), onupdate=datetime.datetime.now(), nullable=False
    )
