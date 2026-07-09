"""
PDF ingestor.

Extracts text page-by-page, chunks each page, generates embeddings via
the shared embedding service, and stores everything in pgvector through
the shared vector store service. Metadata saved per chunk: agent scope,
source filename, page number, chunk index.
"""
from __future__ import annotations

import logging
import os

from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.ingestion.chunker import chunk_text
from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store_service

logger = logging.getLogger(__name__)


def ingest_pdf(db: Session, file_path: str, agent_scope: str) -> int:
    """Ingest a single PDF file. Returns the number of chunks created."""
    filename = os.path.basename(file_path)
    reader = PdfReader(file_path)

    document = vector_store_service.register_document(
        db, filename=filename, file_path=file_path, file_type="pdf", agent_scope=agent_scope
    )

    total_chunks = 0
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to extract text from %s page %d: %s", filename, page_number, exc)
            continue

        page_chunks = chunk_text(text)
        if not page_chunks:
            continue

        embeddings = embedding_service.embed_batch(page_chunks)
        for idx, (chunk, embedding) in enumerate(zip(page_chunks, embeddings)):
            vector_store_service.add_chunk(
                db,
                document_id=document.id,
                agent_scope=agent_scope,
                source=filename,
                chunk_index=total_chunks,
                content=chunk,
                embedding=embedding,
                page_number=page_number,
            )
            total_chunks += 1

    vector_store_service.update_chunk_count(db, document, total_chunks)
    logger.info("Ingested PDF '%s' (scope=%s): %d chunks", filename, agent_scope, total_chunks)
    return total_chunks
