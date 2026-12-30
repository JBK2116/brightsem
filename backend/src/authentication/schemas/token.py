lazy import datetime
lazy from uuid import UUID

from pydantic import BaseModel, ConfigDict
from src.constants import get_app_constants

constants = get_app_constants()


class AccessClaims(BaseModel):
    """
    Claims contained in a JWT access token.
    """

    model_config = ConfigDict(extra="ignore", frozen=True)

    sub: UUID
    iat: datetime.datetime
    type: str
    exp: datetime.datetime
    iss: str
    jti: UUID


class RefreshClaims(BaseModel):
    """
    Claims contained in a JWT refresh token.
    """

    model_config = ConfigDict(extra="ignore", frozen=True)

    sub: UUID
    iat: datetime.datetime
    type: str
    exp: datetime.datetime
    iss: str
    jti: UUID
