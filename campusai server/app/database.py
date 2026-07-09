"""
Database engine, session factory, and FastAPI dependency.

This module is the ONLY place in the application that constructs the
SQLAlchemy engine. Repositories receive a `Session` through the
`get_db` dependency and never open connections themselves.
"""
import logging
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, future=True
)


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""
    pass


def get_db():
    """FastAPI dependency that yields a request-scoped DB session."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def session_scope():
    """Context manager for scripts / ingestion jobs outside of FastAPI."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    """Create all tables and ensure the pgvector extension is enabled."""
    from sqlalchemy import text

    with engine.connect() as conn:
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
        except Exception as exc:  # noqa: BLE001
            conn.rollback()
            logger.warning(
                "Could not create the 'vector' extension automatically (%s). "
                "This is expected if the app's DB user is not a superuser — "
                "ensure init_db.sql has been run once by a superuser, which "
                "already creates this extension.",
                exc,
            )

    # Import models so they are registered on Base.metadata before create_all
    from app.models import university, placement, documents, conversation  # noqa: F401

    Base.metadata.create_all(bind=engine)
    logger.info("Database schema created / verified successfully.")
