from pydantic import BaseModel
from typing import List, Optional
from fastapi import UploadFile


class BatchImportRequest(BaseModel):
    table_name: str


class BatchImportResponse(BaseModel):
    total_records: int
    success_count: int
    error_count: int
    errors: List[str]
    file_name: Optional[str] = None


class BatchImportTemplateResponse(BaseModel):
    table_name: str
    headers: List[str]
    descriptions: List[str]
    csv_template: str
    example_data: dict