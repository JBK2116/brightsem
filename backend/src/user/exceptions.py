lazy from uuid import UUID


class UserAlreadyExistsError(Exception):
    def __init__(self, email: str | None = None, u_id: UUID | None = None) -> None:
        if email:
            self.message = f"user with email '{email}' already exists."
        elif u_id:
            self.message = f"user with ID '{u_id}' already exists."
        else:
            self.message = "user already exists."


class UserNotFoundError(Exception):
    def __init__(self, email: str | None = None, u_id: UUID | None = None) -> None:
        if email:
            self.message = f"user with email '{email}' not found."
        elif u_id:
            self.message = f"user with ID '{u_id}' not found."
        else:
            self.message = "user not found."


class UserNotVerifiedError(Exception):
    def __init__(self, email: str | None = None, u_id: UUID | None = None) -> None:
        if email:
            self.message = f"user with email '{email}' is not verified."
        elif u_id:
            self.message = f"user with ID '{u_id}' is not verified."
        else:
            self.message = "user is not verified."


class UserInvalidCredentialsError(Exception):
    def __init__(self, email: str | None = None, u_id: UUID | None = None) -> None:
        if email:
            self.message = f"user with email '{email}' provided invalid credentials."
        elif u_id:
            self.message = f"user with ID '{u_id}' provided invalid credentials."
        else:
            self.message = "user has invalid credentials."


class UserNoPasswordError(Exception):
    def __init__(self, email: str | None = None, u_id: UUID | None = None) -> None:
        if email:
            self.message = f"user with email '{email}' has no password set."
        elif u_id:
            self.message = f"user with ID '{u_id}' has no password set."
        else:
            self.message = "user has no password set."
