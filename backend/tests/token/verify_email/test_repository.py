import datetime
import uuid

from sqlalchemy import Exists, select
lazy from sqlalchemy.ext.asyncio import AsyncSession
lazy from src.token.utils import TokenUtils
lazy from src.token.verify_email.models import VerifyEmailToken
lazy from src.token.verify_email.repository import VerifyEmailRepository
lazy from src.user.models import User


async def test_save(
    db_session: AsyncSession,
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests saving a verify email token using the VerifyEmailRepository.
    """
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )

    saved_token = await verify_email_repository.save(token=token)

    result = await db_session.scalar(
        select(Exists(select(VerifyEmailToken).where(VerifyEmailToken.id == saved_token.id)))
    )
    assert result is True
    assert saved_token.user_id == saved_user_one.id


async def test_get_by_token_hash(
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a verify email token by its token hash using the VerifyEmailRepository.
    """
    raw_token = token_utils.generate_url_token()
    token_hash = token_utils.hash_url_token(raw_token=raw_token)
    token = VerifyEmailToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await verify_email_repository.save(token=token)

    fetched_token = await verify_email_repository.get_by_token_hash(token_hash=token_hash)
    assert fetched_token is not None
    assert fetched_token.token_hash == token_hash

    missing_hash = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    missing_token = await verify_email_repository.get_by_token_hash(token_hash=missing_hash)
    assert missing_token is None


async def test_get_by_user_id(
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a verify email token by its user ID using the VerifyEmailRepository.
    """
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await verify_email_repository.save(token=token)

    fetched_token = await verify_email_repository.get_by_user_id(u_id=saved_user_one.id)
    assert fetched_token is not None
    assert fetched_token.user_id == saved_user_one.id

    missing_token = await verify_email_repository.get_by_user_id(u_id=uuid.uuid4())
    assert missing_token is None


async def test_delete_by_user_id(
    verify_email_repository: VerifyEmailRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests deleting a verify email token by its user ID using the VerifyEmailRepository.
    """
    token = VerifyEmailToken(
        token_hash=token_utils.hash_url_token(raw_token=token_utils.generate_url_token()),
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await verify_email_repository.save(token=token)

    await verify_email_repository.delete_by_user_id(u_id=saved_user_one.id)

    fetched_token = await verify_email_repository.get_by_user_id(u_id=saved_user_one.id)
    assert fetched_token is None
