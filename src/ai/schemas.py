from typing import Literal

from pydantic import BaseModel


class TriageDecision(BaseModel):
    should_investigate: bool
    severity: Literal["critical", "high", "low", "noise"]
    reason: str
    
    


