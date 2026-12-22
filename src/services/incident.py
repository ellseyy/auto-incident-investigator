from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis


from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.types import Command

  
from src.transport.notifier import send_approval_request
from src.repositories.incident import IncidentRepository, OutboxRepository
from src.models.incident import Incident
from src.schemas.incident import IncidentCreatedEvent, WebhookAlertIn
from src.ai.graph import get_incident_graph
from src.core.config import settings

class IncidentService:
    def __init__(self, session: AsyncSession, redis_client: redis.Redis | None = None):
        self.session = session
        self.incident_repo = IncidentRepository(session)
        self.outbox_repo = OutboxRepository(session)
        self.redis=redis_client

    async def start_investigation(self, incident_id: int, ) -> None:
        """Mark an incident as 'investigating'."""
        await self.incident_repo.mark_investigating(incident_id)
        await self.session.commit()


    async def resolve_incident(self, incident_id: int, approved: bool) -> None:
        db_url = settings.database_url.replace("+asyncpg", "")
        config = {"configurable": {"thread_id": f"incident-{incident_id}"}}
        async with AsyncPostgresSaver.from_conn_string(db_url) as checkpointer:
            graph = get_incident_graph(checkpointer)
            await graph.ainvoke(Command(resume=approved), config=config)

        new_status = "approved" if approved else "rejected"
        await self.incident_repo.update_status(incident_id, new_status)
        await self.session.commit()


    async def investigate_incident(self, event: IncidentCreatedEvent) -> None:
        """Investigate an incident."""
        await self.start_investigation(incident_id=event.incident_id)

        db_url = settings.database_url.replace("+asyncpg", "")
        config = {"configurable": {"thread_id": f"incident-{event.incident_id}"}}

        promt = f"{event.service_name} in {event.environment} has an incident: {event.title}. The raw log is: {event.raw_log}. It occurred at {event.occurred_at}. Please investigate and provide a review."

        async with AsyncPostgresSaver.from_conn_string(db_url) as checkpointer:
            await checkpointer.setup()
            graph = get_incident_graph(checkpointer)
            result = await graph.ainvoke(
                {"messages": [("user", promt)]},
                config=config,
            )

        report_text = result["messages"][-1].text

        if result.get("__interrupt__"):
            await self.incident_repo.save_review(event.incident_id, {"report": report_text}, status="awaiting_approval")
            await self.session.commit()
            await send_approval_request(event.incident_id, report_text)
        else:
            await self.incident_repo.save_review(event.incident_id, {"report": report_text}, status="closed")
            await self.session.commit()



    async def get_incident_by_id(self, incident_id: int) -> Incident | None:
        """Retrieve an incident by its ID."""
        result = await self.incident_repo.get_by_id(incident_id)
        return result




    async def ingest_alert(self, alert: WebhookAlertIn) -> Incident:
        """Process incoming alert and create or update incident."""
        dedup_key = f"dedup:alert:{alert.fingerprint}"
        if self.redis is None:
            raise ValueError("Redis client is not initialized.")
        is_new_window = await self.redis.set(dedup_key, "1", nx=True, ex=60)



        if not is_new_window:
            existing_incident = await self.incident_repo.get_active_by_fingerprint(alert.fingerprint)
            if existing_incident:
                return existing_incident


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
 
    
      