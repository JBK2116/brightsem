from pydantic import BaseModel
from src.constants import get_app_constants
lazy from src.authentication.schemas.shared import _EmailField, _PasswordField

constants = get_app_constants()


class SignupRequest(BaseModel):
    """
    Schema for the signup request body.
    """

    email: _EmailField
    password: _PasswordField
