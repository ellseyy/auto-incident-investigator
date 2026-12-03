from faststream import FastStream
from src.core.broker import broker
from src.core.database import async_session
from src.repositories.incident import IncidentRepository
from src.schemas.incident import IncidentCreatedEvent

app = FastStream(broker)
@broker.subscriber("incidents.investigate")
async def handle_incident_investigation(event: IncidentCreatedEvent) -> None:
    async with async_session() as session:
        repo = IncidentRepository(session)
        await repo.mark_investigating(event.incident_id)
        await session.commit()