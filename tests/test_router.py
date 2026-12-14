import asyncio

import pytest

from jarvis.ai.router import ModelRouter, ModelRouterError


class FakeProvider:
    name = "fake"
    model = "fake-model"
    received_context: str | None = None

    async def chat(self, message: str, *, context: str | None = None) -> str:
        self.received_context = context
        return f"echo:{message}"


def test_router_dispatches_to_default_provider():
    provider = FakeProvider()
    router = ModelRouter({"fake": provider}, default_provider="fake")
    assert asyncio.run(router.chat("hello", context="Use short replies")) == "echo:hello"
    assert provider.received_context == "Use short replies"


def test_router_rejects_unknown_default():
    with pytest.raises(ValueError, match="Unknown default provider"):
        ModelRouter({}, default_provider="missing")


def test_router_rejects_unknown_provider():
    router = ModelRouter({"fake": FakeProvider()}, default_provider="fake")
    with pytest.raises(ModelRouterError, match="Unknown model provider"):
        router.get("missing")
