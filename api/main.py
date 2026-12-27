"""ConversationGPT's local API. The demo echoes a prompt without calling a model."""

import asyncio
import os
from pathlib import Path
from typing import Literal

import psycopg
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(title="ConversationGPT local demo")


class Health(BaseModel):
    status: Literal["ok", "ready", "unavailable"]


class ChatRequest(BaseModel):
    prompt: str = Field(pattern=r"\S")


class ChatReply(BaseModel):
    response: str


class ChatError(BaseModel):
    """Only public guidance may be returned on invalid input."""

    detail: str


@app.get("/healthz")
async def health() -> Health:
    return Health(status="ok")


async def database_ready() -> bool:
    try:
        secret = Path(os.environ["POSTGRES_PASSWORD_FILE"])
        password = secret.read_text(encoding="utf-8").rstrip("\r\n")
        if not password:
            return False

        # libpq uses PGHOST, PGDATABASE and PGUSER. Bound the entire probe,
        # including DNS resolution and the query, even if the server stalls.
        async with asyncio.timeout(3):
            async with await psycopg.AsyncConnection.connect(
                password=password, connect_timeout=2, autocommit=True
            ) as connection:
                cursor = await connection.execute("SELECT 1")
                return await cursor.fetchone() == (1,)
    except (KeyError, OSError, ValueError, psycopg.Error):
        # TimeoutError is an OSError. Never expose database or secret details.
        return False


@app.get("/readyz", responses={503: {"model": Health}})
async def ready(response: Response) -> Health:
    if await database_ready():
        return Health(status="ready")
    response.status_code = 503
    return Health(status="unavailable")


@app.exception_handler(RequestValidationError)
async def invalid_input(
    _request: Request, _error: RequestValidationError
) -> JSONResponse:
    """Keep submitted prompts out of FastAPI's default validation response."""
    error = ChatError(detail="Provide a nonblank string prompt.")
    return JSONResponse(status_code=422, content=error.model_dump())


@app.post("/chat", responses={422: {"model": ChatError}})
async def chat(body: ChatRequest) -> ChatReply:
    """Echo one prompt locally. No AI or database connection is used."""
    return ChatReply(response="Local demo: " + body.prompt)
