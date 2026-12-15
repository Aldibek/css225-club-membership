"""Database engine, session factory and the FastAPI dependency that provides a session."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

settings = get_settings()
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    # Serverless functions are short-lived: open a connection per request on Vercel
    # (the hosted database has its own connection pooler).
    poolclass=NullPool if settings.on_vercel else None,
    # Prepared statements do not work through transaction-mode poolers (PgBouncer).
    connect_args={"prepare_threshold": None},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """One session per request; always closed, rolled back if the request failed."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
