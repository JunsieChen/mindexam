from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from .config import settings

_UNSUPPORTED_PG_PARAMS = {"pgbouncer", "channel_binding"}


def _normalize_url(url: str) -> str:
    """把 Neon / 通用 Postgres 连接串转换为 SQLAlchemy + psycopg3 形式。"""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if not url.startswith("postgresql://"):
        return url

    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k not in _UNSUPPORTED_PG_PARAMS]
    if "sslmode" not in {k for k, _ in query}:
        query.append(("sslmode", "require"))
    return urlunsplit(
        (
            "postgresql+psycopg",
            parts.netloc,
            parts.path,
            urlencode(query),
            parts.fragment,
        )
    )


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
