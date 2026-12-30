from fastapi import status
from fastapi.requests import HTTPConnection
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from src.authentication.router import _ALLOW_LIST_PATHS
from src.authentication.schemas.token import AccessClaims
from src.token.exceptions import InvalidJWTError
lazy from src.token.access.service import AccessTokenService
lazy from starlette.types import ASGIApp, Receive, Scope, Send


class JwtMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        access_service: AccessTokenService,
    ) -> None:
        self.app = app
        self.access_service = access_service

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] == "websocket":
            # NOTE: Websocket connections currently bypass auth.
            # If functionality is later added for websockets in this application,
            # this path here will need to be updated.
            await self.app(scope, receive, send)
            return

        conn = HTTPConnection(scope=scope)
        if scope["method"] == "OPTIONS" or conn.url.path in _ALLOW_LIST_PATHS:
            await self.app(scope, receive, send)
            return

        async def reject(detail: str) -> None:
            resp = JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"detail": detail},
                headers={"WWW-Authenticate": "Bearer"},
            )
            await resp(scope, receive, send)

        token = conn.cookies.get("access_token")
        if token is None:
            await reject("missing required access token")
            return
        try:
            claims = self.access_service.validate(token=token)
            typed_claims = AccessClaims.model_validate(claims)
        except InvalidJWTError:
            await reject("invalid access token")
            return
        except ValidationError:
            await reject("invalid access token")
            return

        conn.state.claims = typed_claims
        await self.app(scope, receive, send)
