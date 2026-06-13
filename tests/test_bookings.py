from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import AsyncBase, Booking, Event
from event_ticketing.dependencies import get_booking_repository, get_idempotency_repository, get_payment_service
from event_ticketing.service.payment_service import PaymentService
from main import app

client = TestClient(app=app)

db_connector = SQLiteDBConnector("sqlite+aiosqlite:///:memory:")


async def override_get_payment_service() -> PaymentService:
    return PaymentService(db_connector, get_booking_repository(), get_idempotency_repository())


@pytest.fixture(autouse=True)
def override_dependencies():
    app.dependency_overrides[get_payment_service] = override_get_payment_service
    yield
    app.dependency_overrides.clear()


async def _create_event() -> Event:
    event = Event(
        title="Show",
        date=datetime.now(timezone.utc) + timedelta(days=10),
        total_tickets=10,
        available_tickets=10,
        ticket_price=Decimal(25.00),
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(event)
        await session.flush()
        session.expunge(event)
        return event


async def _create_booking(
    event_id: str, expires_at: datetime = datetime.now(timezone.utc) + timedelta(minutes=15)
) -> Booking:
    booking = Booking(
        event_id=event_id,
        user_id="user_id",
        status="HELD",
        expires_at=expires_at,
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(booking)
        await session.flush()
        session.expunge(booking)
    return booking


async def test_pay_booking():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)
        # ACT
        response = client.post(
            f"/bookings/{booking.id}/pay",
            json={"card_token": "tok_123"},
            headers={"Idempotency-Key": "key-1"},
        )

        # ASSERT
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "PAID"
        assert data["message"] == "Payment successful"


async def test_idempotency_replay():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)
        headers = {"Idempotency-Key": "key-replay"}

        # ACT
        _ = client.post(
            f"/bookings/{booking.id}/pay",
            json={"card_token": "tok_123"},
            headers=headers,
        )

        response = client.post(
            f"/bookings/{booking.id}/pay",
            json={"card_token": "tok_123"},
            headers=headers,
        )

    # ASSERT
    assert response.status_code == 200
    assert response.json()["status"] == "PAID"


async def test_expired_booking():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id, datetime.now(timezone.utc) - timedelta(minutes=15))

        # ACT
        response = client.post(
            f"/bookings/{booking.id}/pay",
            json={"card_token": "tok_123"},
            headers={"Idempotency-Key": "key-expired"},
        )

    # ASSERT
    assert response.status_code == 410


async def test_pay_missing_idempotency_key():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)

        # ACT
        response = client.post(f"/bookings/{booking.id}/pay", json={"card_token": "tok_123"})

    # ASSERT
    assert response.status_code == 422
