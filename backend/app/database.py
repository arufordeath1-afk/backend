from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool
import os

from app.config import settings

is_sqlite = settings.DATABASE_URL.startswith("sqlite")
is_serverless = bool(os.getenv("VERCEL"))  # Vercel sets this automatically

if is_sqlite:
    engine = create_engine(settings.DATABASE_URL, connect_args={"check_same_thread": False})
elif is_serverless:
    # Each request may run in a fresh function instance, so an app-level
    # connection pool doesn't carry over and can leave stale connections
    # behind. Use NullPool and lean on the database's own pooling (e.g.
    # Neon's pgbouncer endpoint) instead.
    engine = create_engine(settings.DATABASE_URL, poolclass=NullPool)
else:
    # Real connection pooling — used on a long-lived process (Render, Docker, a VPS)
    engine = create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
