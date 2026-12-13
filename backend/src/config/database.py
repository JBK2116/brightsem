from __future__ import annotations

import datetime
from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any
from uuid import UUID, uuid4

from fastapi import Depends
from sqlalchemy import DateTime, create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from src.config.settings import get_settings
lazy from sqlalchemy.exc import DBAPIError

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Generator

    from sqlalchemy import Engine
    from sqlalchemy.ext.asyncio import AsyncEngine


def _sync_database_url() -> str:
    """
    Constructs the synchronous database URL for SQLAlchemy.
    """
    s = get_settings()
    return f"postgresql+psycopg://{s.DB_USER}:{s.DB_PASSWORD}@{s.DB_HOST}:{s.DB_PORT}/{s.DB_NAME}"


def _async_database_url() -> str:
    """
    Constructs the asynchronous database URL for SQLAlchemy.
    """
    s = get_settings()
    return f"postgresql+asyncpg://{s.DB_USER}:{s.DB_PASSWORD}@{s.DB_HOST}:{s.DB_PORT}/{s.DB_NAME}"


@lru_cache
def get_sync_engine() -> Engine:
    """
    Returns a synchronous SQLAlchemy engine instance.
    """
    return create_engine(url=_sync_database_url())


@lru_cache
def get_async_engine() -> AsyncEngine:
    """
    Returns an asynchronous SQLAlchemy engine instance.
    """
    return create_async_engine(url=_async_database_url())


@lru_cache
def get_session_local() -> sessionmaker[Session]:
    """
    Returns a sessionmaker for synchronous database sessions.
    """
    return sessionmaker(bind=get_sync_engine(), autoflush=False, autocommit=False)


@lru_cache
def get_async_session_local() -> async_sessionmaker[AsyncSession]:
    """
    Returns an async sessionmaker for asynchronous database sessions.
    """
    return async_sessionmaker(
        bind=get_async_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


def get_db() -> Generator[Session]:
    """
    Yields a synchronous database connection for use.
    """
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession]:
    """
    Yields an asynchronous database connection for use.
    """
    db = get_async_session_local()()
    try:
        yield db
    finally:
        await db.close()


def db_error(exc: DBAPIError) -> dict[str, Any]:
    """
    Extracts detailed information from a SQLAlchemy DBAPIError for logging purposes.
    Supports psycopg 3 and asyncpg drivers.
    """
    info: dict[str, Any] = {
        "type": type(exc).__name__,
        "error": str(exc),
        "statement": exc.statement,
        "params": exc.params,
    }

    orig = exc.orig
    diag = getattr(orig, "diag", None)

    if diag is not None:  # psycopg 3 driver
        driver_exc, src = orig, diag
        detail_attr, hint_attr = "message_detail", "message_hint"
    else:  # asyncpg driver
        driver_exc = getattr(orig, "__cause__", None) or orig
        src = driver_exc
        detail_attr, hint_attr = "detail", "hint"

    info["driver"] = type(driver_exc).__name__
    info["sqlstate"] = getattr(orig, "sqlstate", None)
    info["detail"] = getattr(src, detail_attr, None)
    info["hint"] = getattr(src, hint_attr, None)

    for name in ("constraint_name", "table_name", "column_name", "schema_name"):
        info[name] = getattr(src, name, None)

    return info


SyncSessionDep = Annotated[Session, Depends(get_db)]
AsyncSessionDep = Annotated[AsyncSession, Depends(get_async_db)]


class Base(DeclarativeBase):
    """
    Base model class for all SQLAlchemy models in the application.
    """

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.datetime.now, nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(True),
        default=datetime.datetime.now,
        onupdate=datetime.datetime.now,
        nullable=False,
    )


class DatabaseExceptionError(Exception):
    def __init__(self, exc: Exception) -> None:
        self.exc = exc
        self.sqlstate = getattr(exc, "sqlstate", None)
        super().__init__(f"database exception occurred: {exc}")
