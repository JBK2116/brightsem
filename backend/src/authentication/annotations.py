from typing import Annotated

from fastapi import Depends, Query, Request
lazy from src.authentication.schemas.token import AccessClaims

_VerifyEmailTokenQuery = Annotated[
    str, Query(description="The verification token sent to the user's email address")
]

_ResetPasswordTokenQuery = Annotated[
    str, Query(description="The reset password token sent to the user's email address")
]


def get_access_claims(request: Request) -> AccessClaims:
    """
    Return the access token claims attached to the request by ``JwtMiddleware``.

    This dependency must only be used on paths that are not in the middleware's
    allow list, where ``JwtMiddleware`` runs and populates ``request.state.claims``.
    On allow-listed paths the claims are never set, so resolving this dependency
    there raises an ``AttributeError``.

    Args:
        request: The incoming request carrying the claims in ``request.state``.

    Returns:
        The validated ``AccessClaims`` from the request's access token.
    """
    return request.state.claims  # ty: ignore[unsound-return]


Claims = Annotated[AccessClaims, Depends(get_access_claims)]
