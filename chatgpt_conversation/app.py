"""Serve the local echo contract for the legacy React development proxy."""

from flask import Flask, Response, jsonify, request

from local_chat import InvalidPromptError, reply_to_prompt

app = Flask(__name__)


@app.post("/chat")
def chat() -> Response | tuple[Response, int]:
    """Return one local reply or a validation error that never echoes submitted data."""
    payload = request.get_json(silent=True)
    prompt = payload.get("prompt") if isinstance(payload, dict) else None
    try:
        reply = reply_to_prompt(prompt)
    except InvalidPromptError:
        return jsonify(detail="Provide a nonblank string prompt."), 422
    return jsonify(response=reply)
