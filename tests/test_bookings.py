from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from event_ticketing.db.db_connector import DBConnector
from event_ticketing.db_models import AsyncBase, Event
from event_ticketing.dependencies import get_booking_service, get_event_service
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService
from main import app

client = TestClient(app=app)

db_connector = DBConnector("sqlite+aiosqlite:///:memory:")


@pytest.fixture(autouse=True)
def override_dependencies():
    app.dependency_overrides[get_event_service] = override_get_event_service
    app.dependency_overrides[get_booking_service] = override_get_booking_service

    yield

    app.dependency_overrides.clear()


async def override_get_event_service() -> EventService:
    return EventService(db_connector)


async def override_get_booking_service() -> BookingService:
    return BookingService(db_connector)


async def test_book_ticket():
    # ARRANGE

    async with db_connector.generate_engine(AsyncBase):
        async with db_connector.get_session() as session, session.begin():
            event = Event(
                title="Concert",
                date=datetime.now() + timedelta(days=30),
                total_tickets=100,
                available_tickets=100,
                ticket_price=Decimal(50.00),
            )
            session.add(event)
            await session.flush()
            session.expunge(event)

        # ACT
        response = client.post(f"/events/{event.id}/book", json={"user_id": "user1"})

    # ASSERT
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "HELD"
    assert data["eventId"] == event.id


async def test_sold_out():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        async with db_connector.get_session() as session, session.begin():
            event = Event(
                title="Concert",
                date=datetime.now() + timedelta(days=30),
                total_tickets=100,
                available_tickets=1,
                ticket_price=Decimal(50.00),
            )
            session.add(event)
            await session.flush()
            session.expunge(event)

        # ACT
        client.post(f"/events/{event.id}/book", json={"user_id": "user1"})
        response = client.post(f"/events/{event.id}/book", json={"user_id": "user2"})

    # ASSERT
    assert response.status_code == 409


async def test_event_not_found():
    # ACT
    async with db_connector.generate_engine(AsyncBase):
        response = client.post("/events/nonexistent/book", json={"user_id": "user1"})

    # ASSERT
    assert response.status_code == 404
