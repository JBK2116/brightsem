from contextlib import asynccontextmanager
from typing import Any
lazy from types import AsyncGeneratorType

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from src.authentication.middleware import JwtMiddleware
from src.authentication.router import router as auth_router
from src.config.logging import setup_logging
from src.config.settings import get_settings
from src.token.access.service import AccessTokenService
lazy from fastapi.responses import JSONResponse

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGeneratorType:
    # startup tasks
    setup_logging()
    yield
    # teardown tasks


app = FastAPI(
    title="Brightsem API",
    description="Brightsem API for application functionality.",
    version="0.0.1",
    contact={
        "name": "Brightsem Team",
        "email": "support@brightsem.com",
        "url": "https://brightsem.com/contact",
    },
    lifespan=lifespan,
)

app.include_router(auth_router, prefix="/api")

app.add_middleware(middleware_class=JwtMiddleware, access_service=AccessTokenService())


@app.get("/")
def hello_app() -> dict[str, Any]:
    return {"message": "Hello, you are connected to brightsem!"}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """
    Handles request validation errors and return them grouped by field.

    Each pydantic error is reduced to a field name: the leading location scope
    (``body``, ``query``, ``path``, ``header``) is dropped and any remaining path
    segments are joined with ``.``. An unpassable JSON body (``json_invalid``) is
    reported under ``body``. Messages for the same field are collected into a list.

    Args:
        request: The incoming request that failed validation.
        exc: The validation error raised by FastAPI.

    Returns:
        A ``422`` response in the format::

            {
                "errors": {
                    "email": ["value is not a valid email address: ..."],
                    "password": ["String should have at least 8 characters"],
                }
            }
    """
    errors: dict[str, list[str]] = {}
    for error in exc.errors():
        if error["type"] == "json_invalid":
            field = "body"
        else:
            loc = error["loc"]
            field = ".".join(map(str, loc[1:] or loc))
        errors.setdefault(field, []).append(error["msg"])
    return JSONResponse(status_code=422, content={"errors": errors})


if __name__ == "__main__":
    if settings.IS_DEV:
        uvicorn.run(app, port=8000)
