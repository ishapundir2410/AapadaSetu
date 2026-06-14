from pydantic import BaseModel

class DisasterInput(BaseModel):
    location: str
    severity: str
    details: dict = {}

class AlertPayload(BaseModel):
    message: str