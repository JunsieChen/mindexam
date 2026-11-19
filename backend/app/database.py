from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from .config import settings


def _normalize_url(url: str) -> str:
    """把 Neon / 通用 Postgres 连接串转换为 SQLAlchemy + psycopg3 形式。"""
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _create_engine():
    url = _normalize_url(settings.database_url)
    if url.startswith("postgresql+psycopg"):
        # Serverless（Vercel）环境无法复用长连接，使用 NullPool 避免耗尽 Neon 连接配额
        return create_engine(url, poolclass=NullPool, pool_pre_ping=True, echo=False)
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=3600,
        pool_size=10,
        max_overflow=20,
        echo=False,
    )


engine = _create_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
