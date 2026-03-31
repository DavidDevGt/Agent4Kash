import httpx

from app.config import settings


class OllamaClient:
    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.ollama_base_url
        self._client = None

    async def get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=120.0,
            )
        return self._client

    async def embed(self, text: str, model: str = None) -> list[float]:
        model = model or settings.ollama_embed_model
        client = await self.get_client()
        response = await client.post(
            "/api/embeddings",
            json={"model": model, "prompt": text},
        )
        response.raise_for_status()
        return response.json()["embedding"]

    async def chat(
        self,
        message: str,
        system_prompt: str = None,
        model: str = None,
    ) -> str:
        model = model or settings.ollama_llm_model
        client = await self.get_client()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": message})
        response = await client.post(
            "/api/chat",
            json={"model": model, "messages": messages, "stream": False},
        )
        response.raise_for_status()
        return response.json()["message"]["content"]

    async def close(self):
        if self._client is not None:
            await self._client.aclose()
            self._client = None


ollama_client = OllamaClient()
