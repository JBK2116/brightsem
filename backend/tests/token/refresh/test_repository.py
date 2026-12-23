import datetime
import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from src.token.refresh.models import RefreshToken
lazy from src.constants import AppConstants
lazy from src.token.refresh.repository import RefreshTokenRepository
lazy from src.token.utils import TokenUtils
lazy from src.user.models import User
lazy from src.user.repository import UserRepository


async def test_save_refresh_token(
    refresh_token_repository: RefreshTokenRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests saving a refresh token using the RefreshTokenRepository.
    """
    token_hash = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # TODO: replace this with the actual hashing logic
    token = RefreshToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    saved_token = await refresh_token_repository.save(token=token)

    assert saved_token is not None
    assert saved_token.token_hash == token_hash
    assert saved_token.user_id == saved_user_one.id


async def test_save_refresh_token_duplicate_user(
    refresh_token_repository: RefreshTokenRepository, saved_user_one: User, token_utils: TokenUtils
) -> None:
    """
    Tests saving a refresh token for a user that already has a refresh token.
    This should raise an IntegrityError due to the unique constraint on user_id.
    """
    token_hash_1 = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # replace this with the actual hashing logic
    token_1 = RefreshToken(
        token_hash=token_hash_1,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await refresh_token_repository.save(token=token_1)

    token_hash_2 = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    token_2 = RefreshToken(
        token_hash=token_hash_2,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )

    with pytest.raises(IntegrityError):
        await refresh_token_repository.save(token=token_2)


async def test_save_refresh_token_duplicate_token_hash(
    app_constants: AppConstants,
    user_repository: UserRepository,
    refresh_token_repository: RefreshTokenRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests saving a refresh token with a duplicate token hash.
    This should raise an IntegrityError due to the unique constraint on token_hash.
    """
    token_hash = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # replace this with the actual hashing logic
    token_1 = RefreshToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await refresh_token_repository.save(token=token_1)

    # Create another user for the second token
    new_user = User(email="j" * app_constants.MIN_EMAIL_LENGTH, password_hash="securepassword_hash")  # noqa: S106 This is not a real password_hash
    new_user = await user_repository.save(user=new_user)
    token_2 = RefreshToken(
        token_hash=token_hash,  # Same token hash as token_1
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=new_user.id,
    )
    with pytest.raises(IntegrityError):
        await refresh_token_repository.save(token=token_2)


async def test_get_by_token_hash(
    refresh_token_repository: RefreshTokenRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a refresh token by its token hash using the RefreshTokenRepository.
    """
    token_hash = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # TODO: replace this with the actual hashing logic
    token = RefreshToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await refresh_token_repository.save(token=token)

    fetched_token = await refresh_token_repository.get_by_token_hash(token_hash=token_hash)
    assert fetched_token is not None
    assert fetched_token.token_hash == token_hash

    missing_hash = token_utils.hash_url_token(raw_token=token_utils.generate_url_token())
    missing_token = await refresh_token_repository.get_by_token_hash(token_hash=missing_hash)
    assert missing_token is None


async def test_get_by_user_id(
    refresh_token_repository: RefreshTokenRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a refresh token by its associated user ID using the RefreshTokenRepository.
    """
    token_hash = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # TODO: replace this with the actual hashing logic
    token = RefreshToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    await refresh_token_repository.save(token=token)
    fetched_token = await refresh_token_repository.get_by_user_id(u_id=saved_user_one.id)
    assert fetched_token is not None
    assert fetched_token.user_id == saved_user_one.id

    missing_token = await refresh_token_repository.get_by_user_id(u_id=uuid.uuid4())
    assert missing_token is None


async def test_get_by_id(
    refresh_token_repository: RefreshTokenRepository,
    saved_user_one: User,
    token_utils: TokenUtils,
) -> None:
    """
    Tests fetching a refresh token by its ID using the RefreshTokenRepository.
    """
    token_hash = token_utils.hash_url_token(
        raw_token=token_utils.generate_url_token()
    )  # TODO: replace this with the actual hashing logic
    token = RefreshToken(
        token_hash=token_hash,
        expires_at=datetime.datetime.now(tz=datetime.UTC) + datetime.timedelta(hours=1),
        user_id=saved_user_one.id,
    )
    saved_token = await refresh_token_repository.save(token=token)
    fetched_token = await refresh_token_repository.get_by_id(token_id=saved_token.id)
    assert fetched_token is not None
    assert fetched_token.id == saved_token.id

    missing_token = await refresh_token_repository.get_by_id(token_id=uuid.uuid4())
    assert missing_token is None
