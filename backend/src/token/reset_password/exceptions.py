lazy from uuid import UUID


class ResetPasswordTokenCooldownError(Exception):
    def __init__(self, cooldown_seconds: int) -> None:
        self.cooldown_seconds = cooldown_seconds
        super().__init__(
            f""" Unable to create a new reset password token due to cooldown.
            Please wait {cooldown_seconds} seconds before requesting a new token. """
        )


class ResetPasswordTokenDuplicateError(Exception):
    def __init__(self, u_id: UUID | None = None) -> None:
        self.u_id = u_id
        if self.u_id:
            super().__init__(f"reset password token for user with id: {u_id!s} already exists.")
        else:
            super().__init__(
                "reset password token already exists, but no identifying information was provided."
            )


class ResetPasswordTokenInvalidError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"reset pass token is invalid due to: {reason}")
