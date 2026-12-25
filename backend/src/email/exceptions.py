class EmailSendError(Exception):
    """Raised when a transactional email cannot be delivered."""

    def __init__(self, recipient: str) -> None:
        self.recipient = recipient
        super().__init__(f"failed to send email to {recipient!r}")
