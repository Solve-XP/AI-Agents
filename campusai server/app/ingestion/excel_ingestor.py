"""Excel (XLSX) ingestor — same RAG-indexing behavior as CSV, per-sheet."""
from __future__ import annotations

import logging
import os

import pandas as pd
from sqlalchemy.orm import Session

from app.ingestion.csv_ingestor import _ingest_dataframe

logger = logging.getLogger(__name__)


def ingest_excel(db: Session, file_path: str, agent_scope: str) -> int:
    """RAG-index every sheet of an XLSX file. Returns total chunks created."""
    filename = os.path.basename(file_path)
    sheets = pd.read_excel(file_path, sheet_name=None)
    total = 0
    for sheet_name, df in sheets.items():
        sheet_filename = f"{filename}::{sheet_name}"
        total += _ingest_dataframe(db, df, sheet_filename, file_path, agent_scope, "xlsx")
    return total
