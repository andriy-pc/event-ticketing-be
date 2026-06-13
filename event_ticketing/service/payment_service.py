import json
from datetime import datetime, timezone
from http import HTTPStatus

from sqlalchemy.exc import IntegrityError

from event_ticketing.data_models import PaymentResponse
from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import IdempotencyRecord
from event_ticketing.exceptions import ConflictException, GoneException, NotFoundException
from event_ticketing.repository.booking.base_booking_repository import BaseBookingRepository
from event_ticketing.repository.idempotency.base_idempotency_repository import BaseIdempotencyRepository


class PaymentService:
    def __init__(
        self,
        db_connector: SQLiteDBConnector,
        booking_repo: BaseBookingRepository,
        idempotency_repo: BaseIdempotencyRepository,
    ) -> None:
        self.db_connector = db_connector
        self.booking_repo = booking_repo
        self.idempotency_repo = idempotency_repo

    async def process_payment(self, booking_id: str, idempotency_key: str) -> tuple[int, PaymentResponse]:

        try:
            async with self.db_connector.get_session() as session, session.begin():
                existing = await self.idempotency_repo.get_by_key(session, idempotency_key)
                if existing:
                    return existing.status_code, PaymentResponse(**json.loads(existing.response_body))

                booking = await self.booking_repo.get_by_id(session, booking_id)
                if not booking:
                    raise NotFoundException("Booking not found")

                if booking.status == "PAID":
                    existing = await self.idempotency_repo.get_by_key(session, idempotency_key)
                    if existing:
                        return existing.status_code, PaymentResponse(**json.loads(existing.response_body))
                    raise ConflictException("Booking already paid")

                if booking.status == "CANCELED":
                    raise GoneException("Booking expired or canceled")

                now = datetime.now(timezone.utc).replace(tzinfo=None)
                if booking.status == "HELD" and booking.expires_at < now:
                    raise GoneException("Booking expired or canceled")

                response = PaymentResponse(booking_id=booking_id, status="PAID", message="Payment successful")
                record = IdempotencyRecord(
                    idempotency_key=idempotency_key,
                    booking_id=booking_id,
                    status_code=200,
                    response_body=json.dumps(response.model_dump()),
                )

                await self.idempotency_repo.create(session, record)
                await self.booking_repo.update_status(session, booking_id, "PAID")
        except IntegrityError:
            async with self.db_connector.get_session() as session:
                existing = await self.idempotency_repo.get_by_key(session, idempotency_key)
                if existing:
                    return existing.status_code, PaymentResponse(**json.loads(existing.response_body))
                return HTTPStatus.OK, response

        return HTTPStatus.OK, response
