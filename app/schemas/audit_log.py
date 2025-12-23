from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional, Any


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    log_id: int
    table_name: str
    record_id: int
    action: str
    old_values: Optional[dict] = None
    new_values: Optional[dict] = None
    changed_by: Optional[int] = None
    changed_at: datetime