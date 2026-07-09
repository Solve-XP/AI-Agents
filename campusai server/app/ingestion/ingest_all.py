"""
Master ingestion entry point.

Run with:
    python -m app.ingestion.ingest_all

Scans every subdirectory of `settings.data_root` (student/, faculty/,
hod/, tp/, admin/, director/, shared/) and ingests every PDF, CSV, and
XLSX file found, using the subdirectory name as the `agent_scope` for
RAG retrieval filtering.
"""
from __future__ import annotations

import logging
import os

from app.config import settings
from app.database import init_db, session_scope
from app.ingestion.csv_ingestor import ingest_csv
from app.ingestion.excel_ingestor import ingest_excel
from app.ingestion.pdf_ingestor import ingest_pdf
from app.logging_config import configure_logging

logger = logging.getLogger(__name__)

VALID_SCOPES = {"student", "faculty", "hod", "tp", "admin", "director", "shared"}


def _iter_files(root: str):
    for scope_dir in sorted(os.listdir(root)):
        scope_path = os.path.join(root, scope_dir)
        if not os.path.isdir(scope_path) or scope_dir not in VALID_SCOPES:
            continue
        for fname in sorted(os.listdir(scope_path)):
            fpath = os.path.join(scope_path, fname)
            if os.path.isfile(fpath):
                yield scope_dir, fpath, fname


def ingest_all() -> None:
    configure_logging()
    logger.info("Starting full ingestion of data root: %s", settings.data_root)
    init_db()

    total_files = 0
    total_chunks = 0

    with session_scope() as db:
        for scope, fpath, fname in _iter_files(settings.data_root):
            ext = fname.lower().rsplit(".", 1)[-1] if "." in fname else ""
            try:
                if ext == "pdf":
                    chunks = ingest_pdf(db, fpath, scope)
                elif ext == "csv":
                    chunks = ingest_csv(db, fpath, scope)
                elif ext in ("xlsx", "xls"):
                    chunks = ingest_excel(db, fpath, scope)
                else:
                    logger.debug("Skipping unsupported file type: %s", fpath)
                    continue
                total_files += 1
                total_chunks += chunks
                logger.info("OK  scope=%-8s file=%-40s chunks=%d", scope, fname, chunks)
            except Exception as exc:  # noqa: BLE001
                logger.error("FAILED to ingest %s: %s", fpath, exc)

    logger.info(
        "Ingestion complete. Files ingested: %d | Total chunks stored: %d", total_files, total_chunks
    )


if __name__ == "__main__":
    ingest_all()
