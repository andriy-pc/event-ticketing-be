# Event Ticketing BE

A ticket booking API built with FastAPI and SQLite (async via aiosqlite). 
Handles concurrent bookings, idempotent payments, and automatic hold expiration.

## Running the Application

### With Docker Compose

```bash
docker-compose up --build
```

The API will be available at `http://localhost:8080`.

### Locally

```bash
uv venv && source .venv/bin/activate
make install
make run
```

## Running Tests

```bash
make test
```

To run a specific test file:

```bash
pytest tests/test_concurrency.py -svv
```

## Architecture
The project follows a layered architecture:
```
Request → Router → Service → Repository (abstract) → SQLite
```

- **Routers** (`event_ticketing/router/`) — FastAPI endpoint definitions. No business logic.
- **Services** (`event_ticketing/service/`) — Business logic, transaction boundaries, validation rules.
- **Repositories** (`event_ticketing/repository/`) — Data access via SQLAlchemy, split into abstract base classes and SQLite-specific implementations.
- **DB layer** (`event_ticketing/db/`) — Engine and session management.
- **Dependencies** (`event_ticketing/dependencies.py`) — FastAPI `Depends()` wiring that composes the object graph.

### Why This Structure

**Abstract repositories** — Each repository has a base class (e.g., `BaseEventRepository`) that defines the contract, and a concrete implementation (e.g., `SQLiteEventRepository`) with database-specific logic. The SQLite implementation uses atomic `UPDATE ... WHERE` for concurrency control. Migrating to PostgreSQL means creating a `PostgresEventRepository` with `SELECT ... FOR UPDATE` and swapping a single line in `dependencies.py` — no service or router changes required.

**FastAPI Depends() DI** — Services receive their repositories and DB connector through constructor injection, wired via FastAPI's dependency injection system. 
This gives us:
- Testability
- Loose coupling
- Composability

### Concurrency

Overbooking is prevented at the database level with an atomic SQL statement:

```sql
UPDATE event SET available_tickets = available_tickets - 1
WHERE id = :event_id AND available_tickets > 0
```

If `available_tickets` is already 0, the `WHERE` clause fails, `rowcount` returns 0, and the service raises a `409 Conflict`. No application-level locks are needed — SQLite's file-level write lock serializes concurrent writes.

WAL journal mode and `busy_timeout=30000` are configured so concurrent readers don't block writers, and writers wait (up to 30s) instead of failing immediately on lock contention.

### Idempotency

The `POST /bookings/{booking_id}/pay` endpoint requires an `Idempotency-Key` header. Before processing payment, the service checks if a record with that key already exists. If it does, the stored response is replayed (including the original status code). If two concurrent requests arrive with the same key, a `UNIQUE` constraint on the idempotency table ensures only one succeeds — the other catches the `IntegrityError`, rolls back, and replays the stored result.

### Hold Expiration

A background asyncio loop runs every 60 seconds, finds all `HELD` bookings past their expiration timestamp, sets them to `CANCELED`, and increments available tickets back on the event.
