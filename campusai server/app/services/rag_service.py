"""
Shared RAG (Retrieval Augmented Generation) service.

This is the single retrieval entry point used by all agents' shared
`rag_search` tool. It applies the caller's agent-specific retrieval
filter (agent_scope) automatically, so agents can never retrieve
documents outside their own scope (except shared/common documents).
"""
import logging

from sqlalchemy.orm import Session

from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store_service

logger = logging.getLogger(__name__)


class RAGService:
    def search(
        self, db: Session, *, query: str, agent_scope: str, top_k: int = 5
    ) -> list[dict]:
        query_embedding = embedding_service.embed_text(query)
        chunks = vector_store_service.similarity_search(
            db, query_embedding=query_embedding, agent_scope=agent_scope, top_k=top_k
        )
        results = []
        for chunk in chunks:
            results.append(
                {
                    "source": chunk.source,
                    "page": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                }
            )
        logger.info(
            "RAG search for scope=%s query=%r returned %d chunks",
            agent_scope,
            query,
            len(results),
        )
        return results

    def format_context(self, results: list[dict]) -> str:
        """Format retrieved chunks into a context block for the LLM prompt."""
        if not results:
            return "No relevant documents were found."
        blocks = []
        for i, r in enumerate(results, start=1):
            page_info = f" (page {r['page']})" if r.get("page") else ""
            blocks.append(f"[Source {i}: {r['source']}{page_info}]\n{r['content']}")
        return "\n\n".join(blocks)


rag_service = RAGService()
