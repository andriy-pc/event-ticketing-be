import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from logging import INFO
from typing import AsyncGenerator

import uvicorn
from fastapi import FastAPI
from starlette.requests import Request
from starlette.responses import JSONResponse

from event_ticketing.db_models import AsyncBase
from event_ticketing.dependencies import get_db_connector
from event_ticketing.exceptions import AppException
from event_ticketing.job.hold_expiration import hold_expiration_loop
from event_ticketing.router import bookings, events

log_format = "[%(asctime)s]::[%(levelname)s]::%(module)s::%(lineno)d::%(message)s"
logging.basicConfig(format=log_format, level=INFO, stream=sys.stdout)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with get_db_connector().generate_engine(AsyncBase):  # type: ignore
        logger.info("App started: DB engine created, watchdog started")

        task = asyncio.create_task(hold_expiration_loop())
        yield

        try:
            task.cancel()
            await task
        except asyncio.CancelledError:
            pass
        logger.info("Background tasks have been stopped.")

    logger.info("App shut down — DB engine disposed")


app = FastAPI(lifespan=lifespan)

app.include_router(events.router)
app.include_router(bookings.router)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080, log_config=None)
