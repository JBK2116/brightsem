import datetime
from uuid import uuid4

import pytest
from sqlalchemy import Exists, select
from sqlalchemy.sql.functions import count
from src.user.exceptions import (
    UserAlreadyExistsError,
    UserInvalidCredentialsError,
    UserNotFoundError,
    UserNotVerifiedError,
)
from src.user.models import User
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.user.service import UserService


async def test_create_email_user(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests creating a user with email and password using the UserService.
    """
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.create_email_user(email="", raw_password="password")  # noqa: S106 This is not a real password

    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.create_email_user(email="valid-email", raw_password="")

    assert await db_session.scalar(select(count()).select_from(User)) == 0

    created_user = await user_service.create_email_user(
        email=user_one.email,
        raw_password="securepassword",  # noqa: S106 This is not a real password
    )

    with pytest.raises(UserAlreadyExistsError):
        await user_service.create_email_user(
            email=created_user.email,
            raw_password="anotherpassword",  # noqa: S106 This is not a real password
        )

    result = await db_session.scalar(select(Exists(select(User).where(User.id == created_user.id))))
    assert result is True
    assert created_user.email == user_one.email
    assert await db_session.scalar(select(count()).select_from(User)) == 1


async def test_create_google_user(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests creating a user with email and Google subject identifier using the UserService.
    """
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.create_google_user(email="", google_sub="google-sub-id")

    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.create_google_user(email="valid-email", google_sub="")

    assert await db_session.scalar(select(count()).select_from(User)) == 0

    created_user = await user_service.create_google_user(
        email=user_one.email,
        google_sub="google-sub-id",
    )

    with pytest.raises(UserAlreadyExistsError):
        await user_service.create_google_user(
            email=created_user.email,
            google_sub="another-google-sub-id",
        )

    result = await db_session.scalar(select(Exists(select(User).where(User.id == created_user.id))))
    assert result is True
    assert created_user.email == user_one.email
    assert created_user.google_sub == "google-sub-id"
    assert created_user.email_verified_at is not None
    assert await db_session.scalar(select(count()).select_from(User)) == 1


async def test_link_google_user(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests linking a Google account to an existing user using the UserService.
    """

    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.link_google_user(email="", google_sub="google-sub-id")

    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.link_google_user(email="valid-email", google_sub="")

    with pytest.raises(UserNotFoundError):
        await user_service.link_google_user(email="invalid-fake-email", google_sub="google-sub-id")

    created_user = await user_service.create_email_user(
        email=user_one.email,
        raw_password="securepassword",  # noqa: S106 This is not a real password
    )

    linked_user = await user_service.link_google_user(
        email=created_user.email,
        google_sub="google-sub-id",
    )

    assert linked_user.google_sub == "google-sub-id"
    assert linked_user.email_verified_at is not None
    assert await db_session.scalar(select(count()).select_from(User)) == 1


async def test_verify_credentials(
    user_service: UserService,
    user_one: User,
) -> None:
    """
    Tests verifying a user's credentials.
    """
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.verify_credentials(email="", raw_password="password")  # noqa: S106 This is not a real password
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.verify_credentials(email="valid-email", raw_password="")
    with pytest.raises(UserNotFoundError):
        await user_service.verify_credentials(email="invalid-fake-email", raw_password="password")  # noqa: S106 This is not a real password
    user = await user_service.create_email_user(email=user_one.email, raw_password="securepassword")  # noqa: S106 This is not a real password
    with pytest.raises(UserInvalidCredentialsError):
        await user_service.verify_credentials(email=user.email, raw_password="insecurepassword")  # noqa: S106 This is not a real password
    verified_user = await user_service.verify_credentials(
        email=user.email,
        raw_password="securepassword",  # noqa: S106 This is not a real password
    )
    assert verified_user.id == user.id


async def test_verify_email(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests marking a users email as verified.
    """
    with pytest.raises(UserNotFoundError):
        await user_service.verify_email(u_id=uuid4())

    saved_user = await user_service.create_email_user(
        email=user_one.email,
        raw_password="securepassword",  # noqa: S106 This is not a real password
    )
    await db_session.refresh(saved_user)
    assert saved_user.email_verified_at is None

    verified_user = await user_service.verify_email(u_id=saved_user.id)
    await db_session.refresh(verified_user)
    assert verified_user.email_verified_at is not None

    already_verified_user = await user_service.verify_email(u_id=saved_user.id)
    await db_session.refresh(already_verified_user)
    assert already_verified_user.id == verified_user.id
    assert already_verified_user.email_verified_at == verified_user.email_verified_at


async def test_verify_reset(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests checking if a user's account state is valid to receive a reset password token.
    """
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.verify_reset(email="")
    with pytest.raises(UserNotFoundError):
        await user_service.verify_reset(email="invalid-fake-email")

    db_session.add(user_one)
    await db_session.flush()

    with pytest.raises(UserNotVerifiedError):
        await user_service.verify_reset(email=user_one.email)

    user_one.email_verified_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()

    user_id = await user_service.verify_reset(email=user_one.email)
    assert user_id == user_one.id


async def test_update_password(
    db_session: AsyncSession, user_service: UserService, user_one: User
) -> None:
    """
    Tests updating a user's password using the UserService.
    """
    with pytest.raises(ValueError):  # noqa: PT011
        await user_service.update_password(u_id=uuid4(), raw_password="")

    with pytest.raises(UserNotFoundError):
        await user_service.update_password(
            u_id=uuid4(),
            raw_password="newpassword",  # noqa: S106 This is not a real password
        )

    created_user = await user_service.create_email_user(
        email=user_one.email,
        raw_password="securepassword",  # noqa: S106 This is not a real password
    )
    await db_session.refresh(created_user)
    original_password_hash = created_user.password_hash

    updated_user = await user_service.update_password(
        u_id=created_user.id,
        raw_password="newpassword",  # noqa: S106 This is not a real password
    )
    await db_session.refresh(updated_user)

    assert updated_user.id == created_user.id
    assert updated_user.password_hash != original_password_hash

    with pytest.raises(UserInvalidCredentialsError):
        await user_service.verify_credentials(
            email=user_one.email,
            raw_password="securepassword",  # noqa: S106 This is not a real password
        )

    verified_user = await user_service.verify_credentials(
        email=user_one.email,
        raw_password="newpassword",  # noqa: S106 This is not a real password
    )
    assert verified_user.id == created_user.id
