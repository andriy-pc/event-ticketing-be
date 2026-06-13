import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from http import HTTPStatus
from unittest.mock import patch

import pytest
from sqlalchemy.exc import IntegrityError
from starlette.testclient import TestClient

from event_ticketing.db.db_connector import SQLiteDBConnector
from event_ticketing.db_models import AsyncBase, Booking, Event, IdempotencyRecord
from event_ticketing.dependencies import get_booking_repository, get_idempotency_repository, get_payment_service
from event_ticketing.exceptions import ConflictException, GoneException, NotFoundException
from event_ticketing.service.payment_service import PaymentService
from main import app

client = TestClient(app=app)

db_connector = SQLiteDBConnector("sqlite+aiosqlite:///:memory:")


def _instantiate_payment_service() -> PaymentService:
    return PaymentService(db_connector, get_booking_repository(), get_idempotency_repository())


async def override_get_payment_service() -> PaymentService:
    return _instantiate_payment_service()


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


async def _create_booking(event_id: str, status: str = "HELD", expires_at: datetime | None = None) -> Booking:
    booking = Booking(
        event_id=event_id,
        user_id="user_id",
        status=status,
        expires_at=expires_at or (datetime.now(timezone.utc) + timedelta(minutes=15)),
    )
    async with db_connector.get_session() as session, session.begin():
        session.add(booking)
        await session.flush()
        session.expunge(booking)
    return booking


async def test_payment_service_success():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)

        # ACT
        status, response = await svc.process_payment(booking.id, "key-success")

    # ASSERT
    assert status == HTTPStatus.OK
    assert response.status == "PAID"
    assert response.booking_id == booking.id


async def test_payment_service_idempotency_replay():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)

        # ACT
        await svc.process_payment(booking.id, "key-replay")
        status, response = await svc.process_payment(booking.id, "key-replay")

    # ASSERT
    assert status == 200
    assert response.status == "PAID"


async def test_payment_service_booking_not_found():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        # ACT / ASSERT
        with pytest.raises(NotFoundException):
            await svc.process_payment("nonexistent", "key-nf")


async def test_payment_service_already_paid():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id, status="PAID")

        # ACT / ASSERT
        with pytest.raises(ConflictException):
            await svc.process_payment(booking.id, "key-paid")


async def test_payment_service_canceled():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id, status="CANCELED")

        # ACT / ASSERT
        with pytest.raises(GoneException):
            await svc.process_payment(booking.id, "key-cancel")


async def test_payment_service_expired():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id, expires_at=datetime.now(timezone.utc) - timedelta(minutes=15))

        # ACT / ASSERT
        with pytest.raises(GoneException):
            await svc.process_payment(booking.id, "key-exp")


async def test_payment_service_integrity_error_fallback():
    # ARRANGE
    svc = _instantiate_payment_service()

    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)

        async def mock_get_by_key(session, key):
            return None

        async def mock_create(session, rec):
            raise IntegrityError("duplicate key", {}, Exception())

        with (
            patch.object(svc.idempotency_repo, "get_by_key", side_effect=mock_get_by_key),
            patch.object(svc.idempotency_repo, "create", side_effect=mock_create),
        ):
            # ACT
            status, response = await svc.process_payment(booking.id, "key-race")

        # ASSERT
        assert status == HTTPStatus.OK
        assert response.status == "PAID"


async def test_payment_service_integrity_error_with_existing():
    # ARRANGE
    svc = _instantiate_payment_service()
    async with db_connector.generate_engine(AsyncBase):
        event = await _create_event()
        booking = await _create_booking(event.id)

        response_body = json.dumps({"booking_id": booking.id, "status": "PAID", "message": "Payment successful"})
        fake_record = IdempotencyRecord(
            idempotency_key="key-race2",
            booking_id=booking.id,
            status_code=200,
            response_body=response_body,
        )

        call_count = {"n": 0}

        async def mock_get_by_key(session, key):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return None
            return fake_record

        async def mock_create(session, rec):
            raise IntegrityError("duplicate key", {}, Exception())

        with (
            patch.object(svc.idempotency_repo, "get_by_key", side_effect=mock_get_by_key),
            patch.object(svc.idempotency_repo, "create", side_effect=mock_create),
        ):
            # ACT
            status, response = await svc.process_payment(booking.id, "key-race2")

        # ASSERT
        assert status == 200
        assert response.status == "PAID"
