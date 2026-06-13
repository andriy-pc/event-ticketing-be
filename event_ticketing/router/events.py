from fastapi import APIRouter, Depends
from starlette.status import HTTP_201_CREATED

from event_ticketing.data_models import (
    BookingCreateRequest,
    BookingResponse,
    EventCreateRequest,
    EventListResponse,
    EventResponse,
)
from event_ticketing.dependencies import get_booking_service, get_event_service
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService

router = APIRouter()


@router.post("/events", response_model=EventResponse, status_code=HTTP_201_CREATED)
async def create_event(
    data: EventCreateRequest, event_service: EventService = Depends(get_event_service)
) -> EventResponse:
    event = await event_service.create_event(data)
    return EventResponse.model_validate(event.to_dict())


@router.get("/events", response_model=EventListResponse)
async def list_events(event_service: EventService = Depends(get_event_service)) -> EventListResponse:
    events = await event_service.list_events()
    return EventListResponse(events=[EventResponse.model_validate(e.to_dict()) for e in events])


@router.post("/events/{event_id}/book", response_model=BookingResponse, status_code=HTTP_201_CREATED)
async def book_ticket(
    event_id: str, data: BookingCreateRequest, booking_service: BookingService = Depends(get_booking_service)
) -> BookingResponse:
    booking = await booking_service.create_booking(event_id, data)

    return BookingResponse.model_validate(booking.to_dict())
