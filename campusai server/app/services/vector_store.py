"""
Shared pgvector vector store service.

Wraps raw SQLAlchemy access to the `document_embeddings` table so that
the RAG service and ingestion pipeline don't need to know SQL details.
Retrieval always applies an `agent_scope` filter (a per-agent retrieval
filter), plus documents scoped as 'shared', which every agent can see.
"""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.documents import Document, DocumentChunk

logger = logging.getLogger(__name__)


class VectorStoreService:
    def add_chunk(
        self,
        db: Session,
        *,
        document_id: int,
        agent_scope: str,
        source: str,
        chunk_index: int,
        content: str,
        embedding: list[float],
        page_number: int | None = None,
    ) -> DocumentChunk:
        chunk = DocumentChunk(
            document_id=document_id,
            agent_scope=agent_scope,
            source=source,
            page_number=page_number,
            chunk_index=chunk_index,
            content=content,
            embedding=embedding,
        )
        db.add(chunk)
        db.flush()
        return chunk

    def similarity_search(
        self,
        db: Session,
        *,
        query_embedding: list[float],
        agent_scope: str,
        top_k: int = 5,
    ) -> list[DocumentChunk]:
        """
        Return the top_k most similar chunks visible to `agent_scope`.
        Every agent can see its own chunks plus chunks scoped as 'shared'.
        """
        allowed_scopes = [agent_scope, "shared"]
        stmt = (
            select(DocumentChunk)
            .where(DocumentChunk.agent_scope.in_(allowed_scopes))
            .order_by(DocumentChunk.embedding.cosine_distance(query_embedding))
            .limit(top_k)
        )
        return list(db.execute(stmt).scalars().all())

    def register_document(
        self, db: Session, *, filename: str, file_path: str, file_type: str, agent_scope: str
    ) -> Document:
        doc = Document(
            filename=filename,
            file_path=file_path,
            file_type=file_type,
            agent_scope=agent_scope,
        )
        db.add(doc)
        db.flush()
        return doc

    def update_chunk_count(self, db: Session, document: Document, count: int) -> None:
        document.total_chunks = count
        db.add(document)
        db.flush()


vector_store_service = VectorStoreService()
