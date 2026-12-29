lazy import datetime
lazy from uuid import UUID

from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    """
    Schema for the user response body.
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    google_sub: str | None
    email_verified_at: datetime.datetime | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
