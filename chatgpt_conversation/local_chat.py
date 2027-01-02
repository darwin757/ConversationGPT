"""Offline chat service for the standalone Flask compatibility app."""


class InvalidPromptError(ValueError):
    """The supplied value cannot be used as a character prompt."""


def reply_to_prompt(prompt: object) -> str:
    """Return a local echo, preserving spacing and repeated inputs.

    Raise InvalidPromptError for blank or non-string values without including
    the input in the exception. No external provider receives the prompt.
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise InvalidPromptError
    return f"Local demo: {prompt}"
