import datetime
import uuid

from sqlalchemy import Exists, select
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.reset_password.models import ResetPasswordToken
lazy from src.token.reset_password.repository import ResetPasswordRepository
lazy from src.token.utils import TokenUtils
lazy from src.user.models import User


async def test_save(
    db_session: AsyncSession,
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests saving a reset password token using the ResetPasswordRepository.
    """
    token = ResetPasswordToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )

    saved_token = await reset_password_repository.save(token=token)

    result = await db_session.scalar(
        select(Exists(select(ResetPasswordToken).where(ResetPasswordToken.id == saved_token.id)))
    )
    assert result is True
    assert saved_token.user_id == saved_user_one.id


async def test_get_by_token_hash(
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a reset password token by its token hash using the ResetPasswordRepository.
    """
    raw_token = token_utils.generate_url_token()
    token_hash = token_utils.hash_url_token(raw_token=raw_token)
    token = ResetPasswordToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await reset_password_repository.save(token=token)

    fetched_token = await reset_password_repository.get_by_token_hash(token_hash=token_hash)
    assert fetched_token is not None
    assert fetched_token.token_hash == token_hash

    missing_hash = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    missing_token = await reset_password_repository.get_by_token_hash(token_hash=missing_hash)
    assert missing_token is None


async def test_get_by_user_id(
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a reset password token by its user ID using the ResetPasswordRepository.
    """
    token = ResetPasswordToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await reset_password_repository.save(token=token)

    fetched_token = await reset_password_repository.get_by_user_id(u_id=saved_user_one.id)
    assert fetched_token is not None
    assert fetched_token.user_id == saved_user_one.id

    missing_token = await reset_password_repository.get_by_user_id(u_id=uuid.uuid4())
    assert missing_token is None


async def test_delete_by_user_id(
    reset_password_repository: ResetPasswordRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests deleting a reset password token by its user ID using the ResetPasswordRepository.
    """
    token = ResetPasswordToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await reset_password_repository.save(token=token)

    await reset_password_repository.delete_by_user_id(u_id=saved_user_one.id)

    fetched_token = await reset_password_repository.get_by_user_id(u_id=saved_user_one.id)
    assert fetched_token is None
