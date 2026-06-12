from sqlalchemy import select, update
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

    async def get_by_id(self, session: AsyncSession, event_id: str) -> Event | None:
        return await session.get(Event, event_id)

    async def decrement_tickets(self, session: AsyncSession, event_id: str) -> bool:
        result = await session.execute(
            update(Event)
            .where(Event.id == event_id, Event.available_tickets > 0)
            .values(available_tickets=Event.available_tickets - 1)
        )
        return result.rowcount == 1  # type: ignore

    async def increment_tickets(self, session: AsyncSession, event_id: str) -> None:
        await session.execute(
            update(Event).where(Event.id == event_id).values(available_tickets=Event.available_tickets + 1)
        )
