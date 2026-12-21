lazy import datetime
lazy from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.config.database import Base
lazy from src.user.models import User


class ResetPasswordToken(Base):
    __tablename__ = "reset_password_tokens"

    token_hash: Mapped[str] = mapped_column(nullable=False)
    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user: Mapped[User] = relationship(lazy="selectin")
    consumed: Mapped[bool] = mapped_column(nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_reset_password_tokens_token_hash"),
        UniqueConstraint("user_id", name="uq_reset_password_tokens_user_id"),
    )
