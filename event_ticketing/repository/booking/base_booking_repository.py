import abc
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from event_ticketing.db_models import Booking


class BaseBookingRepository(abc.ABC):
    async def create(self, session: AsyncSession, booking: Booking) -> Booking:
        session.add(booking)
        await session.flush()
        session.expunge(booking)
        return booking

    async def get_by_id(self, session: AsyncSession, booking_id: str) -> Booking | None:
        return await session.get(Booking, booking_id)

    async def update_status(self, session: AsyncSession, booking_id: str, status: str) -> None:
        await session.execute(
            update(Booking).where(Booking.id == booking_id).values(status=status, updated_at=datetime.now(timezone.utc))
        )

    async def get_expired_holds(self, session: AsyncSession) -> list[Booking]:
        result = await session.execute(
            select(Booking).where(Booking.status == "HELD", Booking.expires_at < datetime.now(timezone.utc))
        )
        bookings: list[Booking] = list(result.scalars().all())
        return bookings
