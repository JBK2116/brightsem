class InvalidJWTError(Exception):
    """Raised when a JWT is invalid or cannot be decoded."""

    def __init__(self, reason: str | None = None) -> None:
        self.reason = reason
        super().__init__(f"invalid JWT token: {reason!s}")
