from fastapi import Depends

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.repository.booking.base_booking_repository import BaseBookingRepository
from event_ticketing.repository.booking.booking_repository import SQLiteBookingRepository
from event_ticketing.repository.event.base_event_repository import BaseEventRepository
from event_ticketing.repository.event.event_repository import SQLiteEventRepository
from event_ticketing.repository.idempotency.base_idempotency_repository import BaseIdempotencyRepository
from event_ticketing.repository.idempotency.idempotency_repository import SQLiteIdempotencyRepository
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService
from event_ticketing.service.payment_service import PaymentService
from event_ticketing.settings import Settings

_settings: Settings | None = None
_db_connector: SQLiteDBConnector | None = None
_event_repository: BaseEventRepository | None = None
_booking_repository: BaseBookingRepository | None = None
_idempotency_repository: BaseIdempotencyRepository | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def get_db_connector() -> SQLiteDBConnector:
    global _db_connector
    if _db_connector is None:
        _db_connector = SQLiteDBConnector(get_settings().database_url)
    return _db_connector


def get_event_repository() -> BaseEventRepository:
    global _event_repository
    if _event_repository is None:
        _event_repository = SQLiteEventRepository()
    return _event_repository


def get_booking_repository() -> BaseBookingRepository:
    global _booking_repository
    if _booking_repository is None:
        _booking_repository = SQLiteBookingRepository()
    return _booking_repository


def get_idempotency_repository() -> BaseIdempotencyRepository:
    global _idempotency_repository
    if _idempotency_repository is None:
        _idempotency_repository = SQLiteIdempotencyRepository()
    return _idempotency_repository


def get_event_service(
    db_connector: SQLiteDBConnector = Depends(get_db_connector),
    event_repository: BaseEventRepository = Depends(get_event_repository),
) -> EventService:
    return EventService(db_connector, event_repository)


def get_booking_service(
    db_connector: SQLiteDBConnector = Depends(get_db_connector),
    event_repository: BaseEventRepository = Depends(get_event_repository),
    booking_repository: BaseBookingRepository = Depends(get_booking_repository),
) -> BookingService:
    return BookingService(db_connector, event_repository, booking_repository)


def get_payment_service(
    db_connector: SQLiteDBConnector = Depends(get_db_connector),
    booking_repository: BaseBookingRepository = Depends(get_booking_repository),
    idempotency_repository: BaseIdempotencyRepository = Depends(get_idempotency_repository),
) -> PaymentService:
    return PaymentService(db_connector, booking_repository, idempotency_repository)
