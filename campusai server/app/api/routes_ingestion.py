"""POST /ingestion/pdf and POST /ingestion/bulk — real-time document/data ingestion endpoints."""
from __future__ import annotations

import logging
import os
import shutil
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.ingestion.csv_ingestor import (
    bulk_import_faculty_csv,
    bulk_import_students_csv,
    ingest_csv,
)
from app.ingestion.excel_ingestor import ingest_excel
from app.ingestion.pdf_ingestor import ingest_pdf
from app.schemas.ingestion import BulkIngestionResponse, IngestionResult

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ingestion", tags=["ingestion"])

UPLOAD_DIR = "/tmp/campusai_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

VALID_SCOPES = {"student", "faculty", "hod", "tp", "admin", "director", "shared"}


def _save_upload(upload: UploadFile) -> str:
    # Save into a unique subdirectory so the ORIGINAL filename is preserved
    # on disk (and therefore in ingested document metadata), while still
    # avoiding filename collisions between concurrent uploads.
    unique_dir = os.path.join(UPLOAD_DIR, uuid.uuid4().hex)
    os.makedirs(unique_dir, exist_ok=True)
    tmp_path = os.path.join(unique_dir, upload.filename)
    with open(tmp_path, "wb") as f:
        shutil.copyfileobj(upload.file, f)
    return tmp_path


@router.post("/pdf", response_model=IngestionResult)
def ingest_pdf_endpoint(
    file: UploadFile = File(...),
    agent_scope: str = Form(...),
    db: Session = Depends(get_db),
) -> IngestionResult:
    if agent_scope not in VALID_SCOPES:
        raise HTTPException(status_code=400, detail=f"agent_scope must be one of {sorted(VALID_SCOPES)}")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are accepted at this endpoint")

    tmp_path = _save_upload(file)
    try:
        chunks = ingest_pdf(db, tmp_path, agent_scope)
    finally:
        os.remove(tmp_path)

    return IngestionResult(
        filename=file.filename, file_type="pdf", agent_scope=agent_scope, chunks_created=chunks, status="success"
    )


@router.post("/bulk", response_model=BulkIngestionResponse)
def ingest_bulk_endpoint(
    files: list[UploadFile] = File(...),
    agent_scope: str = Form(...),
    target: str = Form("generic"),  # generic | students | faculty
    db: Session = Depends(get_db),
) -> BulkIngestionResponse:
    if agent_scope not in VALID_SCOPES:
        raise HTTPException(status_code=400, detail=f"agent_scope must be one of {sorted(VALID_SCOPES)}")

    results: list[IngestionResult] = []
    total_chunks = 0

    for file in files:
        ext = file.filename.lower().rsplit(".", 1)[-1] if "." in file.filename else ""
        if ext not in ("csv", "xlsx", "xls"):
            results.append(
                IngestionResult(filename=file.filename, file_type=ext, agent_scope=agent_scope, chunks_created=0, status="skipped_unsupported_type")
            )
            continue

        tmp_path = _save_upload(file)
        try:
            if target == "students" and ext == "csv":
                count = bulk_import_students_csv(db, tmp_path)
                results.append(IngestionResult(filename=file.filename, file_type=ext, agent_scope=agent_scope, chunks_created=count, status="imported_as_students"))
            elif target == "faculty" and ext == "csv":
                count = bulk_import_faculty_csv(db, tmp_path)
                results.append(IngestionResult(filename=file.filename, file_type=ext, agent_scope=agent_scope, chunks_created=count, status="imported_as_faculty"))
            else:
                chunks = ingest_csv(db, tmp_path, agent_scope) if ext == "csv" else ingest_excel(db, tmp_path, agent_scope)
                total_chunks += chunks
                results.append(IngestionResult(filename=file.filename, file_type=ext, agent_scope=agent_scope, chunks_created=chunks, status="rag_indexed"))
        except Exception as exc:  # noqa: BLE001
            logger.error("Bulk ingestion failed for %s: %s", file.filename, exc)
            results.append(IngestionResult(filename=file.filename, file_type=ext, agent_scope=agent_scope, chunks_created=0, status=f"failed: {exc}"))
        finally:
            os.remove(tmp_path)

    return BulkIngestionResponse(total_files=len(files), total_chunks=total_chunks, results=results)
