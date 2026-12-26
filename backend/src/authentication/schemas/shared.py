from typing import Annotated, Any

from pydantic import (
    AfterValidator,
    EmailStr,
    Field,
    ValidationError,
    ValidatorFunctionWrapHandler,
    WrapValidator,
)
from pydantic_core import PydanticCustomError
from src.constants import get_app_constants

constants = get_app_constants()


def _validate_email(value: Any, handler: ValidatorFunctionWrapHandler) -> str:  # noqa: ANN401
    """
    Pydantic wrap validator that replaces the default email error message.
    """

    try:
        return handler(value)  # ty: ignore[unsound-return]
    except ValidationError as err:
        raise PydanticCustomError("invalid_email", "Please provide a valid email address.") from err


_EmailField = Annotated[EmailStr, WrapValidator(_validate_email)]


def _validate_password(value: str) -> str:
    """
    Pydantic validator function for the password field.
    """

    if not value:
        raise PydanticCustomError("string_too_short", "Password is required.")
    if len(value) < constants.MIN_PASSWORD_LENGTH:
        raise PydanticCustomError(
            "string_too_short",
            "Password must be at least {min_length} characters long.",
            {"min_length": constants.MIN_PASSWORD_LENGTH},
        )
    if len(value) > constants.MAX_PASSWORD_LENGTH:
        raise PydanticCustomError(
            "string_too_long",
            "Password must be at most {max_length} characters long.",
            {"max_length": constants.MAX_PASSWORD_LENGTH},
        )
    return value


_PasswordField = Annotated[
    str,
    Field(
        description="Password",
        json_schema_extra={
            "minLength": constants.MIN_PASSWORD_LENGTH,
            "maxLength": constants.MAX_PASSWORD_LENGTH,
        },
    ),
    AfterValidator(_validate_password),
]
