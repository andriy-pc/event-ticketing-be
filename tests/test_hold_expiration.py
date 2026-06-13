from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import AsyncBase, Booking, Event
from event_ticketing.job.hold_expiration import find_end_cancel
from event_ticketing.repository.booking.booking_repository import SQLiteBookingRepository
from event_ticketing.repository.event.event_repository import SQLiteEventRepository

db_connector = SQLiteDBConnector("sqlite+aiosqlite:///:memory:")


async def _create_event(available_tickets: int = 10) -> Event:
    event = Event(
        title="Show",
        date=datetime.now(timezone.utc) + timedelta(days=10),
        total_tickets=10,
        available_tickets=available_tickets,
        ticket_price=Decimal(25.00),
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(event)
        await session.flush()
        session.expunge(event)
        return event


async def _create_booking(
    event_id: str, expires_at: datetime = datetime.now(timezone.utc) + timedelta(minutes=15)
) -> Booking:
    booking = Booking(
        event_id=event_id,
        user_id="user_id",
        status="HELD",
        expires_at=expires_at,
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(booking)
        await session.flush()
        session.expunge(booking)
    return booking


async def test_hold_expiration_cancels_expired_booking():
    # ARRANGE
    booking_repo = SQLiteBookingRepository()
    event_repo = SQLiteEventRepository()

    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event(available_tickets=9)
        booking = await _create_booking(event.id, expires_at=datetime.now(timezone.utc) - timedelta(days=1))

        # ACT
        with patch("event_ticketing.job.hold_expiration.get_db_connector", return_value=db_connector):
            async with db_connector.get_session() as session:
                await find_end_cancel(booking_repo, event_repo)

        # ASSERT
        async with db_connector.get_session() as session, session.begin():
            updated_booking = await session.get(Booking, booking.id)
            assert updated_booking is not None
            assert updated_booking.status == "CANCELED"

            event = await session.get(Event, event.id)
            assert event.available_tickets == 10
