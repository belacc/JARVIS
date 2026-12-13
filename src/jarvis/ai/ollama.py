import httpx

from jarvis.config import settings


class OllamaError(RuntimeError):
    pass

class OllamaClient:
    def __init__(self) -> None:
        self.name = "ollama"
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.model = settings.ollama_model

    async def chat(self, message: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are JARVIS, a helpful local-first assistant. "
                        "Explain plans clearly. Never claim an action was executed "
                        "unless a trusted tool result confirms it. For actions, "
                        "describe the proposed steps and wait for explicit approval."
                    ),
                },
                {"role": "user", "content": message},
            ],
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(timeout=settings.ollama_timeout_seconds) as client:
                response = await client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()
                return data["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise OllamaError(
                "Could not reach Ollama. Check that it is running and the model is installed."
            ) from exc
