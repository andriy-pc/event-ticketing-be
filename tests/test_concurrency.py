import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import AsyncBase
from event_ticketing.dependencies import (
    get_booking_repository,
    get_booking_service,
    get_event_repository,
    get_event_service,
    get_idempotency_repository,
    get_payment_service,
)
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService
from event_ticketing.service.payment_service import PaymentService
from main import app

db_connector = SQLiteDBConnector("sqlite+aiosqlite:///./test_concurrency.db")


async def override_get_event_service() -> EventService:
    return EventService(db_connector, get_event_repository())


async def override_get_booking_service() -> BookingService:
    return BookingService(db_connector, get_event_repository(), get_booking_repository())


async def override_get_payment_service() -> PaymentService:
    return PaymentService(db_connector, get_booking_repository(), get_idempotency_repository())


@pytest.fixture
async def concurrent_setup():
    app.dependency_overrides[get_event_service] = override_get_event_service
    app.dependency_overrides[get_booking_service] = override_get_booking_service
    app.dependency_overrides[get_payment_service] = override_get_payment_service

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


async def test_concurrent_bookings_no_overbooking(concurrent_setup):
    # ARRANGE
    client = concurrent_setup
    async with db_connector.generate_engine(AsyncBase, drop_existing=True):
        resp = await client.post(
            "/events",
            json={"title": "Limited", "date": "2030-12-01T20:00:00", "total_tickets": 1, "ticket_price": "10.00"},
        )
        event_id = resp.json()["id"]

        # ACT
        tasks = [client.post(f"/events/{event_id}/book", json={"user_id": f"user{i}"}) for i in range(5)]
        results = await asyncio.gather(*tasks)

        # ASSERT
        statuses = [r.status_code for r in results]
        assert statuses.count(201) == 1
        assert statuses.count(409) == 4


async def test_concurrent_duplicate_payments(concurrent_setup):
    # ARRANGE
    client = concurrent_setup
    async with db_connector.generate_engine(AsyncBase, drop_existing=True):
        resp = await client.post(
            "/events",
            json={"title": "Dup Test", "date": "2030-12-01T20:00:00", "total_tickets": 10, "ticket_price": "10.00"},
        )
        event_id = resp.json()["id"]
        booking_resp = await client.post(f"/events/{event_id}/book", json={"user_id": "user1"})
        booking_id = booking_resp.json()["id"]

        # ACT
        tasks = [
            client.post(
                f"/bookings/{booking_id}/pay",
                json={"card_token": "tok_123"},
                headers={"Idempotency-Key": "dup-key"},
            )
            for _ in range(3)
        ]
        results = await asyncio.gather(*tasks)

        # ASSERT
        for r in results:
            assert r.status_code == 200
            assert r.json()["status"] == "PAID"
