from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from event_ticketing.db_models import Event


class EventRepository:
    async def create(self, session: AsyncSession, event: Event) -> Event:
        session.add(event)
        await session.flush()
        session.expunge(event)
        return event

    async def list_all(self, session: AsyncSession) -> list[Event]:
        result = await session.execute(select(Event))
        return list(result.scalars().all())
