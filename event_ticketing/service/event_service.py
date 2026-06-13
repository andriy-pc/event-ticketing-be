from event_ticketing.data_models import EventCreateRequest
from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import Event
from event_ticketing.repository.event.base_event_repository import BaseEventRepository


class EventService:
    def __init__(
        self,
        db_connector: SQLiteDBConnector,
        event_repo: BaseEventRepository,
    ) -> None:
        self.db_connector = db_connector
        self.event_repo = event_repo

    async def create_event(self, data: EventCreateRequest) -> Event:
        event = Event(
            title=data.title,
            date=data.date,
            total_tickets=data.total_tickets,
            available_tickets=data.total_tickets,
            ticket_price=data.ticket_price,
        )
        async with self.db_connector.get_session() as session, session.begin():
            return await self.event_repo.create(session, event)

    async def list_events(self) -> list[Event]:
        async with self.db_connector.get_session() as session:
            return await self.event_repo.list_all(session)
