from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Dict, Any


class ImportErrorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    error_id: int
    file_name: str
    row_data: Dict[str, Any]
    error_message: str
    created_at: datetime