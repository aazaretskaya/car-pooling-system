from sqlalchemy import Column, Integer, TIMESTAMP
from sqlalchemy.sql import func
from app.database import Base


class BaseModel(Base):
    __abstract__ = True
    
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())