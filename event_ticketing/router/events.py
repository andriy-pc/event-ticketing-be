from fastapi import APIRouter, Depends
from starlette.status import HTTP_201_CREATED

from event_ticketing.data_models import EventCreateRequest, EventListResponse, EventResponse
from event_ticketing.dependencies import get_event_service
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
