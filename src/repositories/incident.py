from typing import Any
from datetime import datetime, UTC

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from src.models.incident import Incident, OutboxEvent
from src.schemas.incident import WebhookAlertIn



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

    async def mark_investigating(self, incident_id: int) -> None:
        stmt = update(Incident).where(Incident.id == incident_id, Incident.status == "open").values(status="investigating") 
        await self.session.execute(stmt)

    async def save_review(self, incident_id: int, review: dict[str, Any] | None, status:str="investigated") -> None:
        stmt = update(Incident).where(Incident.id == incident_id).values(review=review, status=status)
        await self.session.execute(stmt)

    async def update_status(self, incident_id: int, status: str) -> None:
        stmt = update(Incident).where(Incident.id == incident_id).values(status=status) 
        await self.session.execute(stmt)

    async def get_by_id(self, incident_id: int) -> Incident | None:
        result = await self.session.get(Incident, incident_id)
        return result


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

    async def get_unprocessed_events(self) -> list[OutboxEvent]:
        select_stmt = select(OutboxEvent).where(OutboxEvent.processed_at.is_(None)).order_by(OutboxEvent.id).limit(10).with_for_update(skip_locked=True)
        result = await self.session.execute(select_stmt)
        return list(result.scalars().all())

    async def mark_as_processed(self, event: OutboxEvent) -> None:
        event.processed_at = datetime.now(UTC)
        await self.session.flush()