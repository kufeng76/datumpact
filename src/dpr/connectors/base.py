"""Contract shared by the embedded and optional remote readers."""
from time import monotonic
from typing import Protocol


class Reader(Protocol):
    """One source view for the whole request, including the manifest and checks."""

    def probe(self, deadline: float) -> None: ...

    def read(self, sql: str, params: dict, deadline: float) -> tuple: ...


def remaining(deadline):
    left = deadline - monotonic()
    if left <= 0:
        raise TimeoutError
    return left
