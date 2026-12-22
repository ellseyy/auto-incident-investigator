from contextlib import asynccontextmanager
import asyncio
from collections.abc import AsyncIterator

from fastapi import FastAPI

from src.core.redis_client import redis_client
from src.transport.api.webhooks import router as webhook_router
from src.transport.api.incident import router as incident_router
from src.core.database import async_session
from src.repositories.incident import OutboxRepository
from src.core.broker import broker

@asynccontextmanager 
async def lifespan(app: FastAPI)-> AsyncIterator[None]:
    """Lifespan context manager to start background tasks."""
    # Start the relay_outbox_loop in the background
    await broker.start()
    task = asyncio.create_task(relay_outbox_loop())
    yield
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    await broker.stop()
    await redis_client.aclose()

app = FastAPI(title="Auto Incident Investigator", lifespan=lifespan)
app.include_router(webhook_router)
app.include_router(incident_router)


async def relay_outbox_loop() -> None:
    while True:
        try:
            async with async_session() as session:
                outbox_repo = OutboxRepository(session)
                events = await outbox_repo.get_unprocessed_events()
                if events:
                    for event in events:
                        await broker.publish(event.payload, queue="incidents.investigate")
                        await outbox_repo.mark_as_processed(event)
                    await session.commit()
        except asyncio.CancelledError: 
            raise
        except Exception as e:
            print(f"Error in relay_outbox_loop: {e}")
        await asyncio.sleep(2)  # Sleep for 2 seconds before checking again