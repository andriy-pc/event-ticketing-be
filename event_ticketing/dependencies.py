from event_ticketing.db.db_connector import DBConnector
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService
from event_ticketing.service.payment_service import PaymentService
from event_ticketing.settings import Settings

_settings: Settings | None = None
_db_connector: DBConnector | None = None
_event_service: EventService | None = None
_booking_service: BookingService | None = None
_payment_service: PaymentService | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def get_db_connector() -> DBConnector:
    global _db_connector
    if _db_connector is None:
        _db_connector = DBConnector(get_settings().database_url)
    return _db_connector


def get_event_service() -> EventService:
    global _event_service
    if _event_service is None:
        _event_service = EventService(get_db_connector())
    return _event_service


def get_booking_service() -> BookingService:
    global _booking_service
    if _booking_service is None:
        _booking_service = BookingService(get_db_connector())
    return _booking_service


def get_payment_service() -> PaymentService:
    global _payment_service
    if _payment_service is None:
        _payment_service = PaymentService(get_db_connector())
    return _payment_service
