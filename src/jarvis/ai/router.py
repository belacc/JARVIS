from jarvis.ai.provider import ModelProvider


class ModelRouterError(RuntimeError):
    pass


class ModelRouter:
    def __init__(self, providers: dict[str, ModelProvider], default_provider: str) -> None:
        self._providers = dict(providers)
        self._default_provider = default_provider
        if default_provider not in self._providers:
            raise ValueError(f"Unknown default provider: {default_provider}")

    def register(self, name: str, provider: ModelProvider) -> None:
        if name in self._providers:
            raise ValueError(f"Provider already registered: {name}")
        self._providers[name] = provider

    def get(self, name: str | None = None) -> ModelProvider:
        provider_name = name or self._default_provider
        try:
            return self._providers[provider_name]
        except KeyError as exc:
            raise ModelRouterError(f"Unknown model provider: {provider_name}") from exc

    async def chat(
        self,
        message: str,
        provider_name: str | None = None,
        *,
        context: str | None = None,
    ) -> str:
        return await self.get(provider_name).chat(message, context=context)
