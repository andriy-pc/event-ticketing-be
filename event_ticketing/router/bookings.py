from fastapi import APIRouter, Depends
from starlette.status import HTTP_201_CREATED

from event_ticketing.data_models import BookingCreateRequest, BookingResponse
from event_ticketing.dependencies import get_booking_service
from event_ticketing.service.booking_service import BookingService

router = APIRouter()


@router.post("/events/{event_id}/book", response_model=BookingResponse, status_code=HTTP_201_CREATED)
async def book_ticket(
    event_id: str, data: BookingCreateRequest, booking_service: BookingService = Depends(get_booking_service)
) -> BookingResponse:
    booking = await booking_service.create_booking(event_id, data)

    return BookingResponse.model_validate(booking.to_dict())
