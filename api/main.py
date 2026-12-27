"""HTTP contracts for the local ConversationGPT demo."""

from typing import Literal

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from application import local_reply, readiness

app = FastAPI(title="ConversationGPT local demo")


class Health(BaseModel):
    status: Literal["ok", "ready", "unavailable"]


class ChatRequest(BaseModel):
    prompt: str = Field(pattern=r"\S")


class ChatReply(BaseModel):
    response: str


@app.get("/healthz")
async def health() -> Health:
    """Report process liveness independently of database availability."""
    return Health(status="ok")


@app.get("/readyz", responses={503: {"model": Health}})
async def ready(response: Response) -> Health:
    """Signal whether the application can currently use its database."""
    if await readiness.is_ready():
        return Health(status="ready")
    response.status_code = 503
    return Health(status="unavailable")


@app.exception_handler(RequestValidationError)
async def invalid_input(
    _request: Request, _error: RequestValidationError
) -> JSONResponse:
    # FastAPI's default validation response includes the submitted input.
    return JSONResponse(
        status_code=422, content={"detail": "Provide a nonblank string prompt."}
    )


@app.post("/chat")
async def chat(body: ChatRequest) -> ChatReply:
    """Return one local reply without using a model or the database."""
    return ChatReply(response=local_reply(body.prompt))
