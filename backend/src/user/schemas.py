lazy import datetime
lazy from uuid import UUID

from pydantic import BaseModel


class UserResponse(BaseModel):
    """
    Schema for the user response body.
    """

    id: UUID
    email: str
    google_sub: str | None
    email_verified_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
