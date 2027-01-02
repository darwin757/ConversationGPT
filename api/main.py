"""HTTP contracts for the local ConversationGPT demo."""

from typing import Literal

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from application import local_reply, readiness

app = FastAPI(title="ConversationGPT local demo")


class Health(BaseModel):
    """Liveness reports ok. Readiness reports ready or unavailable."""

    status: Literal["ok", "ready", "unavailable"]


class ChatRequest(BaseModel):
    """One prompt containing a non-whitespace character. Keep all spacing."""

    prompt: str = Field(pattern=r"\S")


class ChatReply(BaseModel):
    """One local reply that includes the submitted text verbatim."""

    response: str


class ChatError(BaseModel):
    """Only public guidance may be returned on invalid input."""

    detail: str


@app.get("/healthz")
async def health() -> Health:
    """Report process liveness independently of database availability."""
    return Health(status="ok")


@app.get("/readyz", responses={503: {"model": Health}})
async def ready(response: Response) -> Health:
    """Return 200 after a successful probe or 503 without connection details."""
    if await readiness.is_ready():
        return Health(status="ready")
    response.status_code = 503
    return Health(status="unavailable")


@app.exception_handler(RequestValidationError)
async def invalid_input(
    _request: Request, _error: RequestValidationError
) -> JSONResponse:
    """Return fixed 422 guidance without the submitted body or validation details."""
    error = ChatError(detail="Provide a nonblank string prompt.")
    return JSONResponse(status_code=422, content=error.model_dump())


@app.post("/chat", responses={422: {"model": ChatError}})
async def chat(body: ChatRequest) -> ChatReply:
    """Return one local reply without using a model or the database."""
    return ChatReply(response=local_reply(body.prompt))
