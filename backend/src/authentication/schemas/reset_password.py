from typing import Self

from pydantic import BaseModel, model_validator
from pydantic_core import PydanticCustomError
from src.constants import get_app_constants
lazy from src.authentication.schemas.shared import _PasswordField

constants = get_app_constants()


class ResetPasswordRequest(BaseModel):
    """
    Schema for the reset password request body.
    """

    password: _PasswordField
    confirm_password: str

    @model_validator(mode="after")
    def validate_passwords_match(self) -> Self:
        if self.password != self.confirm_password:
            raise PydanticCustomError(
                "passwords_do_not_match", "Password and confirm password do not match."
            )
        return self
