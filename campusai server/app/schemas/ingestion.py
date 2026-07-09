"""Pydantic schemas for ingestion endpoints."""
from __future__ import annotations

from pydantic import BaseModel


class IngestionResult(BaseModel):
    filename: str
    file_type: str
    agent_scope: str
    chunks_created: int
    status: str


class BulkIngestionResponse(BaseModel):
    total_files: int
    total_chunks: int
    results: list[IngestionResult]
