from pydantic import BaseModel
from src.constants import get_app_constants
lazy from src.authentication.schemas.shared import _EmailField, _PasswordField
lazy from src.user.schemas import UserResponse

constants = get_app_constants()


class LoginRequest(BaseModel):
    """
    Schema for the login request body.
    """

    email: _EmailField
    password: _PasswordField


class LoginResponse(BaseModel):
    """
    Schema for the login response body.
    """

    user: UserResponse
