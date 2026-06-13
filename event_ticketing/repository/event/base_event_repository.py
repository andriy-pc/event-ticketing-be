import abc
from abc import ABC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from event_ticketing.db_models import Event


class BaseEventRepository(ABC):
    async def create(self, session: AsyncSession, event: Event) -> Event:
        session.add(event)
        await session.flush()
        session.expunge(event)
        return event

    async def list_all(self, session: AsyncSession) -> list[Event]:
        result = await session.execute(select(Event))
        events: list[Event] = list(result.scalars().all())
        return events

    async def get_by_id(self, session: AsyncSession, event_id: str) -> Event | None:
        return await session.get(Event, event_id)

    @abc.abstractmethod
    async def decrement_tickets(self, session: AsyncSession, event_id: str) -> bool: ...

    @abc.abstractmethod
    async def increment_tickets(self, session: AsyncSession, event_id: str) -> None: ...
