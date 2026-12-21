import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.token.reset_password.exceptions import (
    ResetPasswordTokenCooldownError,
    ResetPasswordTokenInvalidError,
)
from src.token.reset_password.models import ResetPasswordToken
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.reset_password.repository import ResetPasswordRepository
lazy from src.token.reset_password.service import ResetPasswordTokenService
lazy from src.token.utils import TokenUtils
lazy from src.user.models import User


async def test_generate_creates_token(
    db_session: AsyncSession,
    reset_password_service: ResetPasswordTokenService,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests generating a reset password token for a user with no existing token.
    """
    result = await reset_password_service.generate(u_id=saved_user_one.id)

    assert result.raw_token
    assert result.db_token.user_id == saved_user_one.id
    assert result.db_token.token_hash == token_utils.hash_url_token(raw_token=result.raw_token)
    assert result.db_token.consumed is False

    count_result = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert count_result == 1


async def test_generate_raises_cooldown_error(
    reset_password_service: ResetPasswordTokenService, saved_user_one: User
) -> None:
    """
    Tests that generating a reset password token during the cooldown raises an error.
    """
    await reset_password_service.generate(u_id=saved_user_one.id)

    with pytest.raises(ResetPasswordTokenCooldownError):
        await reset_password_service.generate(u_id=saved_user_one.id)


async def test_generate_rotates_token_after_cooldown(
    db_session: AsyncSession,
    reset_password_service: ResetPasswordTokenService,
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests that generating a token after the cooldown rotates the existing token.
    """
    old_token_hash = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    token = ResetPasswordToken(
        token_hash=old_token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
        created_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=10),
    )
    await reset_password_repository.save(token=token)

    result = await reset_password_service.generate(u_id=saved_user_one.id)

    assert result.db_token.token_hash != old_token_hash
    count_result = await db_session.scalar(select(count()).select_from(ResetPasswordToken))
    assert count_result == 1


async def test_validate_marks_token_consumed(
    reset_password_service: ResetPasswordTokenService, saved_user_one: User
) -> None:
    """
    Tests validating a reset password token marks it as consumed.
    """
    result = await reset_password_service.generate(u_id=saved_user_one.id)

    validated = await reset_password_service.validate(raw_token=result.raw_token)

    assert validated.id == result.db_token.id
    assert validated.consumed is True


async def test_validate_raises_invalid_error_not_found(
    reset_password_service: ResetPasswordTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests validating a non-existent reset password token raises an error.
    """
    with pytest.raises(ResetPasswordTokenInvalidError):
        await reset_password_service.validate(raw_token=token_utils.generate_url_token())


async def test_validate_raises_invalid_error_expired(
    reset_password_service: ResetPasswordTokenService,
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests validating an expired reset password token raises an error.
    """
    raw_token = token_utils.generate_url_token()
    token = ResetPasswordToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5),
        user_id=saved_user_one.id,
    )
    await reset_password_repository.save(token=token)

    with pytest.raises(ResetPasswordTokenInvalidError):
        await reset_password_service.validate(raw_token=raw_token)


async def test_validate_raises_invalid_error_consumed(
    reset_password_service: ResetPasswordTokenService, saved_user_one: User
) -> None:
    """
    Tests validating an already-consumed reset password token raises an error.
    """
    result = await reset_password_service.generate(u_id=saved_user_one.id)
    await reset_password_service.validate(raw_token=result.raw_token)

    with pytest.raises(ResetPasswordTokenInvalidError):
        await reset_password_service.validate(raw_token=result.raw_token)
