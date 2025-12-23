from sqlalchemy import Column, Integer, String, JSON, TIMESTAMP
from sqlalchemy.sql import func
from app.database import Base


class ImportError(Base):
    __tablename__ = "import_errors"
    
    error_id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String(255), nullable=False)
    row_data = Column(JSON, nullable=False)
    error_message = Column(String, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())