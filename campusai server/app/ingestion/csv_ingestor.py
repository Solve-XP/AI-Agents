"""
CSV ingestor.

Every CSV under data/ is made searchable through the shared RAG tools:
each row is rendered into a readable text line, chunked, embedded, and
stored in pgvector (same as PDFs). Additionally, `bulk_import_structured`
supports directly importing rows into real PostgreSQL tables (students /
faculty) for the POC's "Bulk CSV import" administrative feature.
"""
from __future__ import annotations

import logging
import os

import pandas as pd
from sqlalchemy.orm import Session

from app.ingestion.chunker import chunk_text
from app.repositories.university_repo import university_repo
from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store_service

logger = logging.getLogger(__name__)


def _dataframe_to_text(df: pd.DataFrame) -> str:
    lines = []
    for _, row in df.iterrows():
        line = ", ".join(f"{col}={row[col]}" for col in df.columns)
        lines.append(line)
    return "\n".join(lines)

def read_csv_with_fallback(file_path: str) -> pd.DataFrame:
    """Read CSV with common encoding fallbacks."""
    encodings = ["utf-8", "utf-8-sig", "cp1252", "latin1"]

    last_error = None
    for encoding in encodings:
        try:
            return pd.read_csv(file_path, encoding=encoding)
        except UnicodeDecodeError as e:
            last_error = e

    raise last_error


def ingest_csv(db: Session, file_path: str, agent_scope: str) -> int:
    """RAG-index a CSV file. Returns number of chunks created."""
    filename = os.path.basename(file_path)
    df = read_csv_with_fallback(file_path)
    return _ingest_dataframe(db, df, filename, file_path, agent_scope, "csv")


def _ingest_dataframe(
    db: Session, df: pd.DataFrame, filename: str, file_path: str, agent_scope: str, file_type: str
) -> int:
    document = vector_store_service.register_document(
        db, filename=filename, file_path=file_path, file_type=file_type, agent_scope=agent_scope
    )
    text = _dataframe_to_text(df)
    chunks = chunk_text(text, chunk_size=1200, overlap=100)
    if not chunks:
        vector_store_service.update_chunk_count(db, document, 0)
        return 0

    embeddings = embedding_service.embed_batch(chunks)
    for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        vector_store_service.add_chunk(
            db,
            document_id=document.id,
            agent_scope=agent_scope,
            source=filename,
            chunk_index=idx,
            content=chunk,
            embedding=embedding,
        )

    vector_store_service.update_chunk_count(db, document, len(chunks))
    logger.info("Ingested %s '%s' (scope=%s): %d chunks", file_type.upper(), filename, agent_scope, len(chunks))
    return len(chunks)


def bulk_import_students_csv(db: Session, file_path: str) -> int:
    """Directly import a students CSV into the `students` table."""
    df = read_csv_with_fallback(file_path)
    rows = df.to_dict(orient="records")
    created = university_repo.bulk_create_students(db, rows)
    return len(created)


def bulk_import_faculty_csv(db: Session, file_path: str) -> int:
    """Directly import a faculty CSV into the `faculty` table."""
    df = read_csv_with_fallback(file_path)
    rows = df.to_dict(orient="records")
    created = university_repo.bulk_create_faculty(db, rows)
    return len(created)
