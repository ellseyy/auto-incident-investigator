from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ConfigDict

class WebhookAlertIn(BaseModel):
    alert_id: str
    fingerprint: str  = Field(min_length=1, max_length=255)
    service_name: str  = Field(min_length=1, max_length=255)
    environment: str  = Field(min_length=1, max_length=255)
    title: str  = Field(min_length=1, max_length=255)
    severity: str  = Field(min_length=1, max_length=50)
    raw_log: str  = Field(min_length=1)
    occurred_at: datetime

class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fingerprint: str
    service_name: str
    environment: str
    title: str
    severity: str
    raw_log: str
    status: str
    occurrences_count: int
    occurred_at: datetime
    created_at: datetime
    review: dict[str, Any] | None


class IncidentCreatedEvent(BaseModel):
    incident_id: int
    fingerprint: str
    service_name: str
    environment: str
    title: str
    severity: str
    raw_log: str
    occurred_at: datetime
    created_at: datetime
