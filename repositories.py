from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import Incident, OutboxEvent
from schemas import WebhookAlertIn


class IncidentRepository:

    def __init__(self,session: AsyncSession):
        self.session = session

    async def get_active_by_fingerprint(self, fingerprint: str) -> Incident | None:
        select_stmt = select(Incident).where(Incident.fingerprint == fingerprint, Incident.status != 'closed')
        result = await self.session.execute(select_stmt)
        return result.scalar_one_or_none()


    async def create_incident(self, incident_data: WebhookAlertIn) -> Incident:
        incident = Incident(
            fingerprint=incident_data.fingerprint,
            service_name=incident_data.service_name,
            environment=incident_data.environment,
            title=incident_data.title,
            severity=incident_data.severity,
            raw_log=incident_data.raw_log,
            occurred_at=incident_data.occurred_at
        )
        self.session.add(incident)
        await self.session.flush()
        return incident

    async def increment_occurrences(self, incident: Incident) -> None:
        incident.occurrences_count += 1
        await self.session.flush()



class OutboxRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_event(self, event_type: str, payload: dict[str,Any]) -> OutboxEvent:
        event = OutboxEvent(
            event_type=event_type,
            payload=payload
        )
        self.session.add(event)
        await self.session.flush()
        return event
    