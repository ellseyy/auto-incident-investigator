from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.incident import IncidentService
from src.schemas.incident import WebhookAlertIn, IncidentResponse
import redis.asyncio as redis
from src.core.database import get_db
from src.core.redis_client import get_redis





router = APIRouter(tags=["Webhooks"])

"""Validate incoming alert (WebhookAlertIn), process via IncidentService, 
and serialize the resulting Incident model as IncidentResponse."""

@router.post("/webhook/alert", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def receive_alert(alert: WebhookAlertIn, redis_client: redis.Redis = Depends(get_redis), session: AsyncSession = Depends(get_db)):
    """Receive incoming alert from webhook and process it."""
    service = IncidentService(session, redis_client)
    return await service.ingest_alert(alert)