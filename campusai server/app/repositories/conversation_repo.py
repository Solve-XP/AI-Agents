"""Conversation repository — persists and retrieves chat turn history."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import ConversationHistory


class ConversationRepository:
    def add_turn(
        self, db: Session, *, session_id: str, agent: str, role: str, content: str,
        tool_name: str | None = None,
    ) -> ConversationHistory:
        turn = ConversationHistory(
            session_id=session_id, agent=agent, role=role, content=content, tool_name=tool_name
        )
        db.add(turn)
        db.flush()
        return turn

    def get_history(self, db: Session, session_id: str, limit: int = 20) -> list[dict]:
        stmt = (
            select(ConversationHistory)
            .where(ConversationHistory.session_id == session_id)
            .order_by(ConversationHistory.created_at.asc())
            .limit(limit)
        )
        rows = db.execute(stmt).scalars().all()
        return [{"role": r.role, "content": r.content} for r in rows if r.role in ("user", "assistant")]


conversation_repo = ConversationRepository()
