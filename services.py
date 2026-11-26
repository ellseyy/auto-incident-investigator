from sqlalchemy.exc import IntegrityError
from models import Incident
from schemas import WebhookAlertIn
from sqlalchemy.ext.asyncio import AsyncSession
from repositories import IncidentRepository, OutboxRepository

class IncidentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.incident_repo = IncidentRepository(session)
        self.outbox_repo = OutboxRepository(session)


    async def ingest_alert(self, alert: WebhookAlertIn) -> Incident:
        """Process incoming alert and create or update incident."""

        try:
            incident = await self.incident_repo.get_active_by_fingerprint(alert.fingerprint)
            if incident:
                await self.incident_repo.increment_occurrences(incident)
            else:
                incident = await self.incident_repo.create_incident(alert)
                await self.outbox_repo.create_event("incident_created", {
                    "incident_id": incident.id,
                    "fingerprint": incident.fingerprint,
                    "service_name": incident.service_name,
                    "environment": incident.environment,
                    "title": incident.title,
                    "severity": incident.severity,
                    "raw_log": incident.raw_log,
                    "occurred_at": incident.occurred_at.isoformat(),
                    "created_at": incident.created_at.isoformat()
                })
            await self.session.commit()
            return incident
        except IntegrityError:
            await self.session.rollback()
            incident = await self.incident_repo.get_active_by_fingerprint(alert.fingerprint)
            if incident:
                await self.incident_repo.increment_occurrences(incident)
                await self.session.commit()
                return incident 
            raise 
 
    
        