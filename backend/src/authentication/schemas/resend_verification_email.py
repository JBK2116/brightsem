from pydantic import BaseModel
lazy from src.authentication.schemas.shared import _EmailField


class ResendVerificationEmailRequest(BaseModel):
    """
    Schema for resending a verification email.
    """

    email: _EmailField
