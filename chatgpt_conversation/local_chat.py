"""Offline chat service for the standalone Flask compatibility app."""


class InvalidPromptError(ValueError):
    """The supplied value cannot be used as a character prompt."""


def reply_to_prompt(prompt: object) -> str:
    """Validate a prompt without trimming meaningful spaces or contacting a provider."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise InvalidPromptError
    return f"Local demo: {prompt}"
