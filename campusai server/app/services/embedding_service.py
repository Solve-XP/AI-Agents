"""
Shared embedding service backed by Ollama's embedding models
(default: nomic-embed-text, 768 dimensions).

Used by both the ingestion pipeline (to embed chunks) and the RAG
service (to embed queries at retrieval time). Exactly one instance
is shared across the whole application.
"""
import logging

from langchain_ollama import OllamaEmbeddings

from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self) -> None:
        self._client = OllamaEmbeddings(
            model=settings.ollama_embed_model,
            base_url=settings.ollama_base_url,
        )
        self._dimension = settings.vector_dimension

    def embed_text(self, text: str) -> list[float]:
        try:
            return self._client.embed_query(text)
        except Exception as exc:  # pragma: no cover - depends on live Ollama server
            logger.error("Embedding generation failed: %s", exc)
            # Return a zero-vector fallback so ingestion/retrieval doesn't crash
            # the whole pipeline when Ollama is unreachable.
            return [0.0] * self._dimension

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        try:
            return self._client.embed_documents(texts)
        except Exception as exc:  # pragma: no cover
            logger.error("Batch embedding generation failed: %s", exc)
            return [[0.0] * self._dimension for _ in texts]


# Singleton instance shared by ingestion + RAG service
embedding_service = EmbeddingService()
