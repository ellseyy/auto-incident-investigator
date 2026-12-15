from faststream import FastStream

from src.core.broker import broker
from src.core.database import async_session
from src.schemas.incident import IncidentCreatedEvent
from src.services.incident import IncidentService


app = FastStream(broker)

@broker.subscriber("incidents.investigate")
async def handle_incident_investigation(event: IncidentCreatedEvent) -> None:
    async with async_session() as session:
        incident_service = IncidentService(session)
        await incident_service.start_investigation(event.incident_id)