import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.sql.functions import count
from src.token.verify_email.exceptions import (
    UserAlreadyVerifiedError,
    VerifyEmailTokenCooldownError,
    VerifyEmailTokenInvalidError,
)
from src.token.verify_email.models import VerifyEmailToken
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.utils import TokenUtils
lazy from src.token.verify_email.repository import VerifyEmailRepository
lazy from src.token.verify_email.service import VerifyEmailTokenService
lazy from src.user.models import User


async def test_generate_creates_token(
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests generating a verify email token for a user with no existing token.
    """
    result = await verify_email_service.generate(u_id=saved_user_one.id)

    assert result.raw_token
    assert result.db_token.user_id == saved_user_one.id
    assert result.db_token.token_hash == token_utils.hash_url_token(raw_token=result.raw_token)
    assert result.db_token.consumed is False

    count_result = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert count_result == 1


async def test_generate_raises_cooldown_error(
    verify_email_service: VerifyEmailTokenService, saved_user_one: User
) -> None:
    """
    Tests that generating a verify email token during the cooldown raises an error.
    """
    await verify_email_service.generate(u_id=saved_user_one.id)

    with pytest.raises(VerifyEmailTokenCooldownError):
        await verify_email_service.generate(u_id=saved_user_one.id)


async def test_generate_raises_user_already_verified_error(
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests that generating a verify email token for an already-verified user raises an error.
    """
    saved_user_one.email_verified_at = datetime.datetime.now(tz=datetime.UTC)
    await db_session.flush()

    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await verify_email_repository.save(token=token)

    with pytest.raises(UserAlreadyVerifiedError):
        await verify_email_service.generate(u_id=saved_user_one.id)


async def test_generate_rotates_token_after_cooldown(
    db_session: AsyncSession,
    verify_email_service: VerifyEmailTokenService,
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests that generating a token after the cooldown rotates the existing token.
    """
    old_token_hash = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    token = VerifyEmailToken(
        token_hash=old_token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
        created_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=10),
    )
    await verify_email_repository.save(token=token)

    result = await verify_email_service.generate(u_id=saved_user_one.id)

    assert result.db_token.token_hash != old_token_hash
    count_result = await db_session.scalar(select(count()).select_from(VerifyEmailToken))
    assert count_result == 1


async def test_validate_marks_token_consumed(
    verify_email_service: VerifyEmailTokenService, saved_user_one: User
) -> None:
    """
    Tests validating a verify email token marks it as consumed.
    """
    result = await verify_email_service.generate(u_id=saved_user_one.id)

    validated = await verify_email_service.validate(raw_token=result.raw_token)

    assert validated.id == result.db_token.id
    assert validated.consumed is True


async def test_validate_raises_invalid_error_not_found(
    verify_email_service: VerifyEmailTokenService, token_utils: TokenUtils
) -> None:
    """
    Tests validating a non-existent verify email token raises an error.
    """
    with pytest.raises(VerifyEmailTokenInvalidError):
        await verify_email_service.validate(raw_token=token_utils.generate_url_token())


async def test_validate_raises_invalid_error_expired(
    verify_email_service: VerifyEmailTokenService,
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests validating an expired verify email token raises an error.
    """
    raw_token = token_utils.generate_url_token()
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=raw_token),
        expires_at=datetime.datetime.now(tz=datetime.UTC) - datetime.timedelta(minutes=5),
        user_id=saved_user_one.id,
    )
    await verify_email_repository.save(token=token)

    with pytest.raises(VerifyEmailTokenInvalidError):
        await verify_email_service.validate(raw_token=raw_token)


async def test_validate_raises_invalid_error_consumed(
    verify_email_service: VerifyEmailTokenService, saved_user_one: User
) -> None:
    """
    Tests validating an already-consumed verify email token raises an error.
    """
    result = await verify_email_service.generate(u_id=saved_user_one.id)
    await verify_email_service.validate(raw_token=result.raw_token)

    with pytest.raises(VerifyEmailTokenInvalidError):
        await verify_email_service.validate(raw_token=result.raw_token)
