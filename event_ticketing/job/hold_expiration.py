import asyncio
import logging

from event_ticketing.dependencies import get_db_connector
from event_ticketing.repository.booking.booking_repository import SQLiteBookingRepository
from event_ticketing.repository.event.event_repository import SQLiteEventRepository

logger = logging.getLogger(__name__)


async def hold_expiration_loop() -> None:
    booking_repo = SQLiteBookingRepository()
    event_repo = SQLiteEventRepository()

    while True:
        await asyncio.sleep(60)
        await find_end_cancel(booking_repo, event_repo)


async def find_end_cancel(booking_repo: SQLiteBookingRepository, event_repo: SQLiteEventRepository) -> None:
    async with get_db_connector().get_session() as session, session.begin():
        try:
            expired = await booking_repo.get_expired_holds(session)

            for booking in expired:
                await booking_repo.update_status(session, booking.id, "CANCELED")
                await event_repo.increment_tickets(session, booking.event_id)
        except Exception as e:
            logger.exception("Hold expiration failed: %s", e)
            await session.rollback()
