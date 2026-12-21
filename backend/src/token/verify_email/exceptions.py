lazy from uuid import UUID


class VerifyEmailTokenCooldownError(Exception):
    def __init__(self, cooldown_seconds: int) -> None:
        self.cooldown_seconds = cooldown_seconds
        super().__init__(
            f""" Unable to create a new verify email token due to cooldown.
            Please wait {cooldown_seconds} seconds before requesting a new token. """
        )


class VerifyEmailTokenDuplicateError(Exception):
    def __init__(self, token_hash: str | None = None, u_id: UUID | None = None) -> None:
        self.token_hash = token_hash
        self.u_id = u_id
        if self.token_hash:
            super().__init__(f"verify email token with hash: {token_hash} already exists.")
        elif self.u_id:
            super().__init__(f"verify email token for user with id: {u_id!s} already exists.")
        else:
            super().__init__(
                "verify email token already exists, but no identifying information was provided."
            )


class VerifyEmailTokenInvalidError(Exception):
    def __init__(self, raw_token: str, reason: str) -> None:
        self.raw_token = raw_token
        super().__init__(f"verify email token with value: {raw_token} is invalid. {reason}")


class UserAlreadyVerifiedError(Exception):
    def __init__(self, u_id: UUID) -> None:
        self.u_id = u_id
        super().__init__(
            f"user with id: {u_id!s} is already verified and cannot be verified again."
        )
