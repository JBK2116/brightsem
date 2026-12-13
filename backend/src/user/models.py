lazy import datetime

from sqlalchemy import CheckConstraint, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from src.config.database import Base
from src.constants import get_app_constants

constants = get_app_constants()


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(constants.MAX_EMAIL_LENGTH),
        CheckConstraint(
            sqltext=f"length(email) >= {constants.MIN_EMAIL_LENGTH}", name="ck_email_min_length"
        ),
        nullable=False,
    )
    password_hash: Mapped[str | None] = mapped_column(
        String(constants.MAX_PASSWORD_HASH_LENGTH), nullable=True
    )
    google_sub: Mapped[str | None] = mapped_column(
        String(constants.GOOGLE_SUB_MAX_LENGTH), nullable=True
    )
    email_verified_at: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("email", name="uq_users_email"),
        UniqueConstraint("google_sub", name="uq_users_google_sub"),
    )
