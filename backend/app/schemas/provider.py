import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProviderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_name: str
    contact_name: str
    email: str
    phone: str
    pickup_address: str
    demo_identity: bool
    created_at: datetime
