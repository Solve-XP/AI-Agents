"""
Document and embedding models backing the shared RAG service.

`Document` records one ingested source file (PDF, CSV, XLSX).
`DocumentChunk` stores one chunk of text plus its pgvector embedding,
along with metadata (agent, source, document, page, chunk index) so
that retrieval can be filtered per-agent.
"""
import datetime as dt

from pgvector.sqlalchemy import Vector
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import settings
from app.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(400))
    file_path: Mapped[str] = mapped_column(String(700))
    file_type: Mapped[str] = mapped_column(String(20))  # pdf|csv|xlsx
    agent_scope: Mapped[str] = mapped_column(String(30), index=True)  # student|faculty|hod|tp|admin|director|shared
    total_chunks: Mapped[int] = mapped_column(Integer, default=0)
    ingested_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class DocumentChunk(Base):
    __tablename__ = "document_embeddings"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id"))
    agent_scope: Mapped[str] = mapped_column(String(30), index=True)
    source: Mapped[str] = mapped_column(String(400))
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(settings.vector_dimension))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    document: Mapped["Document"] = relationship(back_populates="chunks")
