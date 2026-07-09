"""
Shared SQL service.

Provides generic, reusable read helpers on top of SQLAlchemy Core that
repositories and tools can use instead of writing raw SQL inline.
NOTE: per the architecture, tools and the workflow never touch SQL
directly — only this service and the repository layer do.
"""
import logging
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class SQLService:
    def execute_scalar(self, db: Session, query: str, params: dict[str, Any] | None = None):
        result = db.execute(text(query), params or {})
        row = result.first()
        return row[0] if row else None

    def execute_all(self, db: Session, query: str, params: dict[str, Any] | None = None):
        result = db.execute(text(query), params or {})
        return [dict(row._mapping) for row in result.fetchall()]

    def count(self, db: Session, table: str, where_clause: str = "1=1", params: dict | None = None) -> int:
        query = f"SELECT COUNT(*) FROM {table} WHERE {where_clause}"  # noqa: S608 (internal, trusted callers only)
        return self.execute_scalar(db, query, params) or 0


sql_service = SQLService()
