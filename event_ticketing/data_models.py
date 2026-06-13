from datetime import datetime, timezone
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class EventCreateRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    title: str = Field(min_length=1, max_length=255)
    date: datetime
    total_tickets: int = Field(gt=0)
    ticket_price: Decimal = Field(gt=0)

    @field_validator("date")
    @classmethod
    def date_must_be_future(cls, v: datetime) -> datetime:

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if v.tzinfo is not None:
            v = v.replace(tzinfo=None)
        if v <= now:
            raise ValueError("Event date must be in the future")
        return v


class EventResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    title: str
    date: datetime
    total_tickets: int
    available_tickets: int
    ticket_price: Decimal
    created_at: datetime


class EventListResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    events: list[EventResponse]


class BookingCreateRequest(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    user_id: str = Field(min_length=1)


class BookingResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: str
    event_id: str
    user_id: str
    status: str
    expires_at: datetime
    created_at: datetime


class PaymentRequest(BaseModel):
    card_token: str = Field(min_length=1)


class PaymentResponse(BaseModel):
    booking_id: str
    status: str
    message: str
