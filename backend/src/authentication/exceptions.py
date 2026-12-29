class ResendVerificationEmailError(Exception):
    def __init__(self, email: str, message: str = "Failed to resend verification email") -> None:
        self.email = email
        self.message = message
        super().__init__(f"{self.message}: {self.email}")


class SendResetPasswordEmailError(Exception):
    def __init__(self, email: str, message: str = "Failed to send reset password email") -> None:
        self.email = email
        self.message = message
        super().__init__(f"{self.message}: {self.email}")
