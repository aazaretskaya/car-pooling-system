from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    DB_USER: str = "carpooldb_user"
    DB_PASSWORD: str = "CarPoolDB2024!Secure"
    DB_NAME: str = "carpooldb"
    DB_HOST: str = "postgres"
    DB_PORT: str = "5432"
    
    class Config:
        env_file = ".env"


settings = Settings()