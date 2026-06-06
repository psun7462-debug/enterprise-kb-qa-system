from typing import Any

import hashlib
import json
import math

import httpx
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.redis import get_redis_client


class LLMService:
    def __init__(self) -> None:
        self.timeout = settings.ai_timeout_seconds
        self.client = httpx.Client(
            timeout=self.timeout,
            limits=httpx.Limits(
                max_connections=settings.ai_max_connections,
                max_keepalive_connections=settings.ai_max_keepalive_connections,
            ),
        )

    def _headers(self, api_key: str, purpose: str) -> dict[str, str]:
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"{purpose} API Key 未配置，请在 backend/.env 中配置",
            )
        return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        cached_embeddings, missing_items = self._load_embedding_cache(texts)
        if not missing_items:
            return [embedding for embedding in cached_embeddings if embedding is not None]

        if settings.embedding_provider.lower() == "local":
            computed = [(index, self._local_embedding(text)) for index, text in missing_items]
            return self._merge_and_cache_embeddings(texts, cached_embeddings, computed)

        payload = {"model": settings.embedding_model, "input": [text for _, text in missing_items]}
        try:
            response = self.client.post(
                f"{settings.effective_embedding_base_url}/embeddings",
                json=payload,
                headers=self._headers(settings.effective_embedding_api_key, "Embedding"),
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Embedding API 调用失败：{exc.response.text}") from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Embedding API 网络错误：{exc}") from exc

        data: dict[str, Any] = response.json()
        embeddings = [item["embedding"] for item in sorted(data.get("data", []), key=lambda item: item.get("index", 0))]
        if len(embeddings) != len(missing_items):
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Embedding API 返回数量与输入数量不一致")
        computed = [(missing_items[index][0], embedding) for index, embedding in enumerate(embeddings)]
        return self._merge_and_cache_embeddings(texts, cached_embeddings, computed)

    def chat(self, messages: list[dict[str, str]]) -> str:
        payload = {"model": settings.chat_model, "messages": messages, "temperature": 0.2}
        try:
            response = self.client.post(
                f"{settings.effective_chat_base_url}/chat/completions",
                json=payload,
                headers=self._headers(settings.effective_chat_api_key, "Chat"),
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Chat API 调用失败：{exc.response.text}") from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Chat API 网络错误：{exc}") from exc

        data: dict[str, Any] = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Chat API 未返回有效回答")
        return choices[0]["message"]["content"].strip()

    def stream_chat(self, messages: list[dict[str, str]]):
        payload = {"model": settings.chat_model, "messages": messages, "temperature": 0.2, "stream": True}
        try:
            with self.client.stream(
                "POST",
                f"{settings.effective_chat_base_url}/chat/completions",
                json=payload,
                headers=self._headers(settings.effective_chat_api_key, "Chat"),
            ) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line:
                        continue
                    if line.startswith("data:"):
                        line = line.removeprefix("data:").strip()
                    if line == "[DONE]":
                        break
                    try:
                        data: dict[str, Any] = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    choices = data.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    content = delta.get("content")
                    if content:
                        yield str(content)
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Chat API 调用失败：{exc.response.text}") from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Chat API 网络错误：{exc}") from exc

    def close(self) -> None:
        self.client.close()

    def _load_embedding_cache(self, texts: list[str]) -> tuple[list[list[float] | None], list[tuple[int, str]]]:
        cached_embeddings: list[list[float] | None] = [None] * len(texts)
        missing_items: list[tuple[int, str]] = []
        client = get_redis_client()
        if not client or settings.embedding_cache_ttl_seconds <= 0:
            return cached_embeddings, list(enumerate(texts))

        for index, text in enumerate(texts):
            cache_key = self._embedding_cache_key(text)
            try:
                cached = client.get(cache_key)
            except Exception:
                cached = None
            if cached:
                try:
                    cached_embeddings[index] = json.loads(cached)
                    continue
                except json.JSONDecodeError:
                    pass
            missing_items.append((index, text))
        return cached_embeddings, missing_items

    def _merge_and_cache_embeddings(
        self,
        texts: list[str],
        cached_embeddings: list[list[float] | None],
        computed: list[tuple[int, list[float]]],
    ) -> list[list[float]]:
        client = get_redis_client()
        for index, embedding in computed:
            cached_embeddings[index] = embedding
            if client and settings.embedding_cache_ttl_seconds > 0:
                try:
                    client.setex(self._embedding_cache_key(texts[index]), settings.embedding_cache_ttl_seconds, json.dumps(embedding))
                except Exception:
                    pass
        if any(embedding is None for embedding in cached_embeddings):
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Embedding 缓存合并失败")
        return [embedding for embedding in cached_embeddings if embedding is not None]

    def _embedding_cache_key(self, text: str) -> str:
        provider = settings.embedding_provider.lower()
        model = settings.embedding_model if provider != "local" else f"local-{settings.local_embedding_dimensions}"
        digest = hashlib.sha256(f"{provider}:{model}:{text}".encode("utf-8")).hexdigest()
        return f"embedding:{digest}"

    def _local_embedding(self, text: str) -> list[float]:
        dimensions = settings.local_embedding_dimensions
        vector = [0.0] * dimensions
        normalized = "".join(text.lower().split())
        tokens = self._embedding_tokens(normalized)
        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            bucket = int.from_bytes(digest[:4], "little") % dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[bucket] += sign
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]

    def _embedding_tokens(self, text: str) -> list[str]:
        if not text:
            return ["empty"]
        tokens = [text[index : index + size] for size in (1, 2, 3) for index in range(max(1, len(text) - size + 1))]
        return tokens[:4000]


llm_service = LLMService()
