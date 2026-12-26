from pydantic import BaseModel
lazy from src.authentication.schemas.shared import _EmailField


class ForgotPassword(BaseModel):
    """
    Schema for the forgot password request body.
    """

    email: _EmailField
