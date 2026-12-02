"""Security helpers — environment variable resolution."""

import os


def resolve_required(name: str) -> str:
    """Return env var value or raise EnvironmentError."""
    val = os.environ.get(name)
    if not val:
        raise EnvironmentError(
            f"Required environment variable '{name}' is not set"
        )
    return val
