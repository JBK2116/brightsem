from contextlib import asynccontextmanager
from typing import Any
lazy from types import AsyncGeneratorType

import uvicorn
from fastapi import FastAPI
from src.config.logging import setup_logging
from src.config.settings import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGeneratorType:
    # startup tasks
    setup_logging()
    yield
    # teardown tasks


app = FastAPI(lifespan=lifespan)


@app.get("/")
def hello_app() -> dict[str, Any]:
    return {"message": "Hello, you are connected to brightsem!"}


if __name__ == "__main__":
    if settings.IS_DEV:
        uvicorn.run(app, port=8000)
