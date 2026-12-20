"""Trim a completed chat history without splitting parallel tool calls."""

MAX_MESSAGES = 30


def recent_history(messages):
    """Keep the system prompt and the longest complete suffix that fits."""
    if len(messages) <= MAX_MESSAGES:
        return messages

    start = len(messages) - (MAX_MESSAGES - 1)
    # A suffix can lose the assistant that issued a batch, but cannot
    # lose replies to a retained call. Skip all replies to a dropped call.
    while start < len(messages) and messages[start]["role"] == "tool":
        start += 1
    return [messages[0], *messages[start:]]
