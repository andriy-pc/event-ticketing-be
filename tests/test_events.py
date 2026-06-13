from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from starlette.testclient import TestClient

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import AsyncBase, Event
from event_ticketing.dependencies import (
    get_booking_repository,
    get_booking_service,
    get_event_repository,
    get_event_service,
)
from event_ticketing.service.booking_service import BookingService
from event_ticketing.service.event_service import EventService
from main import app

client = TestClient(app=app)

db_connector = SQLiteDBConnector("sqlite+aiosqlite:///:memory:")


async def override_get_event_service() -> EventService:
    return EventService(db_connector, get_event_repository())


async def override_get_booking_service() -> BookingService:
    return BookingService(db_connector, get_event_repository(), get_booking_repository())


@pytest.fixture(autouse=True)
def override_dependencies():
    app.dependency_overrides[get_event_service] = override_get_event_service
    app.dependency_overrides[get_booking_service] = override_get_booking_service
    yield
    app.dependency_overrides.clear()


async def _create_event(available_tickets: int = 100) -> Event:
    event = Event(
        title="Concert",
        date=datetime.now() + timedelta(days=30),
        total_tickets=100,
        available_tickets=available_tickets,
        ticket_price=Decimal(50.00),
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(event)
        await session.flush()
        session.expunge(event)
    return event


async def test_create_event():
    # ARRANGE
    create_event_request = {
        "title": "Concert",
        "date": (datetime.now() + timedelta(days=30)).isoformat(),
        "total_tickets": 100,
        "ticket_price": "50.00",
    }

    # ACT
    async with db_connector.generate_engine(AsyncBase):
        response = client.post("/events", json=create_event_request)

    # ASSERT
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Concert"
    assert data["totalTickets"] == 100
    assert data["availableTickets"] == 100
    assert data["id"]


async def test_list_events():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        await _create_event()
        # ACT
        response = client.get("/events")

    # ASSERT
    assert response.status_code == 200
    data = response.json()
    assert len(data["events"]) == 1
    assert data["events"][0]["title"] == "Concert"


async def test_create_event_validation_error():
    # ACT
    response = client.post(
        "/events",
        json={"title": "", "date": "2030-12-01T20:00:00", "total_tickets": 0, "ticket_price": "0"},
    )
    # ASSERT
    assert response.status_code == 422


async def test_create_event_past_date_rejected():
    # ACT
    response = client.post(
        "/events",
        json={"title": "Past Event", "date": "2020-01-01T00:00:00", "total_tickets": 10, "ticket_price": "10.00"},
    )
    # ASSERT
    assert response.status_code == 422


async def test_book_ticket():
    # ARRANGE
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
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
        event = await _create_event(available_tickets=0)
        # ACT
        response = client.post(f"/events/{event.id}/book", json={"user_id": "user2"})

    # ASSERT
    assert response.status_code == 409


async def test_event_not_found():
    # ACT
    async with db_connector.generate_engine(AsyncBase):
        response = client.post("/events/nonexistent/book", json={"user_id": "user1"})

    # ASSERT
    assert response.status_code == 404
