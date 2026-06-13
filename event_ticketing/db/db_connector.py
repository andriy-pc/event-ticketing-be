import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)


class SQLiteDBConnector:
    def __init__(self, db_url: str) -> None:
        self._async_engine: AsyncEngine = None  # type: ignore
        self._async_session: "async_sessionmaker[AsyncSession]" = None  # type: ignore
        self.db_url = db_url

    @asynccontextmanager
    async def generate_engine(
        self, orm_base: DeclarativeBase, drop_existing: bool = False
    ) -> AsyncGenerator[None, None]:

        logger.info("creating async engine")
        self._async_engine = create_async_engine(
            self.db_url,
            echo=False,
            connect_args={"timeout": 30},
        )

        @event.listens_for(self._async_engine.sync_engine, "connect")
        def set_sqlite_pragma(dbapi_conn, connection_record):  # type: ignore
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()

        async with self._async_engine.begin() as conn:
            if drop_existing:
                await conn.run_sync(orm_base.metadata.drop_all)
            await conn.run_sync(orm_base.metadata.create_all)
        self._async_session = async_sessionmaker(self._async_engine)
        try:
            yield
        finally:
            logger.info("disposing async engine")
            await self._async_engine.dispose()

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:

        session = self._async_session()
        try:
            yield session
        finally:
            await session.close()
