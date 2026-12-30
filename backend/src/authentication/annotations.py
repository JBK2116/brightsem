from typing import Annotated

from fastapi import Query

_VerifyEmailTokenQuery = Annotated[
    str, Query(description="The verification token sent to the user's email address")
]

_ResetPasswordTokenQuery = Annotated[
    str, Query(description="The reset password token sent to the user's email address")
]
