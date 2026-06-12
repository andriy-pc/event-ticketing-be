from datetime import datetime, timedelta, timezone

from event_ticketing.data_models import BookingCreateRequest
from event_ticketing.db.db_connector import DBConnector
from event_ticketing.db_models import Booking
from event_ticketing.exceptions import ConflictException, NotFoundException
from event_ticketing.repository.booking_repository import BookingRepository
from event_ticketing.repository.event_repository import EventRepository

HODL_DURATION_MINUTES = 15


class BookingService:
    def __init__(self, db_connector: DBConnector) -> None:
        self.db_connector = db_connector
        self.event_repo = EventRepository()
        self.booking_repo = BookingRepository()

    async def create_booking(self, event_id: str, data: BookingCreateRequest) -> Booking:
        async with self.db_connector.get_session() as session, session.begin():
            event = await self.event_repo.get_by_id(session, event_id)
            if not event:
                raise NotFoundException("Event not found")

            now = datetime.now(timezone.utc).replace(tzinfo=None)
            booking = Booking(
                event_id=event_id,
                user_id=data.user_id,
                status="HELD",
                expires_at=now + timedelta(minutes=HODL_DURATION_MINUTES),
                created_at=now,
                updated_at=now,
            )

            success = await self.event_repo.decrement_tickets(session, event_id)
            if not success:
                raise ConflictException(f"No tickets available for event: {event.title}")

            booking = await self.booking_repo.create(session, booking)

        return booking
