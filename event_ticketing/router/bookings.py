from fastapi import APIRouter, Depends, Header
from fastapi.responses import JSONResponse

from event_ticketing.data_models import PaymentRequest, PaymentResponse
from event_ticketing.dependencies import get_payment_service
from event_ticketing.exceptions import ValidationException
from event_ticketing.service.payment_service import PaymentService

router = APIRouter()


@router.post("/bookings/{booking_id}/pay", response_model=PaymentResponse)
async def pay_booking(
    booking_id: str,
    data: PaymentRequest,
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
    payment_service: PaymentService = Depends(get_payment_service),
) -> JSONResponse:
    if not idempotency_key:
        raise ValidationException("Idempotency-Key header is required")

    status_code, response = await payment_service.process_payment(booking_id, idempotency_key)
    return JSONResponse(status_code=status_code, content=response.model_dump())
