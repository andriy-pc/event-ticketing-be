import abc

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from event_ticketing.db_models import IdempotencyRecord


class BaseIdempotencyRepository(abc.ABC):
    async def get_by_key(self, session: AsyncSession, key: str) -> IdempotencyRecord | None:
        result = await session.execute(select(IdempotencyRecord).where(IdempotencyRecord.idempotency_key == key))
        return result.scalar_one_or_none()

    async def create(self, session: AsyncSession, record: IdempotencyRecord) -> IdempotencyRecord:
        session.add(record)
        await session.flush()
        session.expunge(record)
        return record
