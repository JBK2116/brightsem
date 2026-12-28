lazy from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from main import app
from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    create_async_engine,
)
from src.config.database import Base, get_async_db
from src.constants import AppConstants
from src.token.verify_email.service import VerifyEmailTokenService
from src.user.models import User
from src.user.repository import UserRepository
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture(scope="session")
def postgres_container() -> Generator[PostgresContainer]:
    """
    Yields a PostgresContainer instance for use in tests.
    """
    with PostgresContainer("postgres:16-alpine") as postgres:
        yield postgres


@pytest_asyncio.fixture()
async def db_engine(postgres_container: PostgresContainer) -> AsyncGenerator[AsyncEngine]:
    """
    Yields a asynchronous SQLAlchemy Engine connected to the PostgresContainer for use in tests.
    """
    connection_url = URL.create(
        drivername="postgresql+asyncpg",
        username=postgres_container.username,
        password=postgres_container.password,
        host=postgres_container.get_container_host_ip(),
        port=postgres_container.get_exposed_port(5432),
        database=postgres_container.dbname,
    )
    engine = create_async_engine(connection_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine: AsyncEngine) -> AsyncGenerator[AsyncSession]:
    """
    Yields a SQLAlchemy AsyncSession for use in tests, with a rollback after each test to
    ensure isolation.
    """
    async with db_engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(bind=connection, join_transaction_mode="create_savepoint")
        yield session
        await session.close()
        await transaction.rollback()


@pytest_asyncio.fixture(scope="function")
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient]:
    app.dependency_overrides[get_async_db] = lambda: db_session
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        timeout=10.0,
        max_redirects=5,
        default_encoding="utf-8",
    ) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def user_repository(db_session):
    """
    Yields a UserRepository instance for use in tests.
    """

    return UserRepository(db_session)


@pytest.fixture
def app_constants() -> AppConstants:
    """
    Yields an instance of AppConstants for use in tests.
    """
    return AppConstants()


@pytest.fixture
def user_one():
    return User(email="test1email.com")


@pytest.fixture
def user_two():
    return User(email="test2email.com")


@pytest_asyncio.fixture(scope="function")
async def saved_user_one(db_session: AsyncSession, user_one: User) -> User:
    """
    Fixture to save user_one to the database and return the saved instance.
    """
    db_session.add(user_one)
    await db_session.commit()
    await db_session.refresh(user_one)
    return user_one


@pytest_asyncio.fixture(scope="function")
async def svaed_user_two(db_session: AsyncSession, user_two: User) -> User:
    """
    Fixture to save user_two to the database and return the saved instance.
    """
    db_session.add(user_two)
    await db_session.commit()
    await db_session.refresh(user_two)
    return user_two


@pytest.fixture
def verify_email_service(db_session: AsyncSession) -> VerifyEmailTokenService:
    return VerifyEmailTokenService(db_session)
