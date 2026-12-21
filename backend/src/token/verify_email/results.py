from dataclasses import dataclass

lazy from src.token.verify_email.models import VerifyEmailToken


@dataclass(frozen=True)
class GenerateVerifyEmailTokenResult:
    """Result of generating a verify email token."""

    raw_token: str
    db_token: VerifyEmailToken
