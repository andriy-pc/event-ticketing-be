from event_ticketing.db.db_connector import DBConnector
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService

_db_connector: DBConnector | None = None
_event_service: EventService | None = None
_booking_service: BookingService | None = None


def get_db_connector() -> DBConnector:
    global _db_connector
    if _db_connector is None:
        _db_connector = DBConnector()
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
