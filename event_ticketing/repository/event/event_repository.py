from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from event_ticketing.db_models import Event
from event_ticketing.repository.event.base_event_repository import BaseEventRepository


class SQLiteEventRepository(BaseEventRepository):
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
