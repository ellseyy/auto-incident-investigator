from fastapi import FastAPI, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from services import IncidentService
from schemas import WebhookAlertIn, IncidentResponse

app = FastAPI(title="Auto Incident Investigator")



"""Validate incoming alert (WebhookAlertIn), process via IncidentService, 
and serialize the resulting Incident model as IncidentResponse."""

@app.post("/webhook/alert", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def receive_alert(alert: WebhookAlertIn, session: AsyncSession = Depends(get_db)):
    """Receive incoming alert from webhook and process it."""
    service = IncidentService(session)
    return await service.ingest_alert(alert)

