"""
Document repository.

Handles metadata queries for ingested documents (not the embeddings
themselves — that's the vector_store_service's job). Used by ingestion
endpoints and shared RAG tools to list what has been ingested.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.documents import Document


class DocumentRepository:
    def list_documents(self, db: Session, agent_scope: str | None = None) -> list[Document]:
        stmt = select(Document).order_by(Document.ingested_at.desc())
        if agent_scope:
            stmt = stmt.where(Document.agent_scope == agent_scope)
        return list(db.execute(stmt).scalars().all())

    def get_by_filename(self, db: Session, filename: str) -> Document | None:
        return db.execute(
            select(Document).where(Document.filename == filename)
        ).scalar_one_or_none()

    def delete_document(self, db: Session, document_id: int) -> bool:
        doc = db.get(Document, document_id)
        if not doc:
            return False
        db.delete(doc)
        db.flush()
        return True


document_repo = DocumentRepository()
