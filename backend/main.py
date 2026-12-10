from typing import Any

import uvicorn
from fastapi import FastAPI
from src.config.settings import get_settings

settings = get_settings()

app = FastAPI()


@app.get("/")
def hello_app() -> dict[str, Any]:
    return {"message": "Hello, you are connected to brightsem!"}


if __name__ == "__main__":
    if settings.IS_DEV:
        uvicorn.run(app, port=8000)
