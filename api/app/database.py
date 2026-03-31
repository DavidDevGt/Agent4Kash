from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy import text

from app.config import settings


def _parse_pragmas(pragmas_str: str) -> dict[str, str]:
    pragmas = {}
    for pragma in pragmas_str.split(";"):
        pragma = pragma.strip()
        if not pragma:
            continue
        if "=" in pragma:
            key, value = pragma.split("=", 1)
            pragmas[key.strip()] = value.strip()
    return pragmas


_engine = None
_async_session_maker = None
Base = declarative_base()


def get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(
            settings.database_url,
            echo=settings.env == "development",
            connect_args={"check_same_thread": False},
        )
    return _engine


def get_session_maker():
    global _async_session_maker
    if _async_session_maker is None:
        _async_session_maker = async_sessionmaker(
            get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _async_session_maker


async def init_db():
    engine = get_engine()
    pragmas = _parse_pragmas(settings.database_pragmas)
    async with engine.begin() as conn:
        for key, value in pragmas.items():
            await conn.execute(text(f"PRAGMA {key}={value}"))
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None


async def get_db() -> AsyncSession:
    session_maker = get_session_maker()
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
