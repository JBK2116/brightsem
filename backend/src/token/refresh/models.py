lazy import datetime
lazy from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.config.database import Base
from src.constants import get_app_constants
lazy from src.user.models import User

constants = get_app_constants()


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    expires_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    user: Mapped[User] = relationship(lazy="selectin")
    token_hash: Mapped[str] = mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_refresh_tokens_token_hash"),
        UniqueConstraint("user_id", name="uq_refresh_tokens_user_id"),
    )
