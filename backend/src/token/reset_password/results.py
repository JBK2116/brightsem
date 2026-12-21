from dataclasses import dataclass

lazy from src.token.reset_password.models import ResetPasswordToken


@dataclass(frozen=True)
class GenerateResetPasswordTokenResult:
    """Result of generating a reset password token."""

    raw_token: str
    db_token: ResetPasswordToken
