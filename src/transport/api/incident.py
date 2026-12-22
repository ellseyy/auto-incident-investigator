

from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, status

from src.schemas.incident import IncidentResponse
from src.services.incident import IncidentService
from src.core.database import get_db


router = APIRouter(tags=["Incidents"])

"""Get incident by ID endpoint. Retrieves an incident by its ID using IncidentService and returns it as IncidentResponse."""

@router.get("/incidents/{incident_id}", response_model=IncidentResponse, status_code=status.HTTP_200_OK)
async def get_incident(incident_id: int, session: AsyncSession = Depends(get_db)):
    """Retrieve an incident by its ID."""
    service = IncidentService(session)
    incident = await service.get_incident_by_id(incident_id)
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found")
    return incident