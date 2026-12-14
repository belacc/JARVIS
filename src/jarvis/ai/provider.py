from typing import Protocol


class ModelProvider(Protocol):
    """Common async interface for local or remote model providers."""

    name: str
    model: str

    async def chat(self, message: str, *, context: str | None = None) -> str:
        ...
