from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from contextlib import asynccontextmanager

from app.database import engine, Base
from app.routers import (
    users, cars, addresses, trips, 
    bookings, payments, reviews,  # Добавлены payments и reviews
    reports, batch_import, import_errors
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создание таблиц при запуске
    logger.info("Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
    yield
    # Очистка при завершении
    logger.info("Shutting down...")


app = FastAPI(
    title="Car Pooling System API",
    description="Информационная система для организации совместных поездок",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3000",  # если будет фронтенд
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"]
)

# Подключение роутеров
app.include_router(users.router, prefix="/api")
app.include_router(cars.router, prefix="/api")
app.include_router(addresses.router, prefix="/api")
app.include_router(trips.router, prefix="/api")
app.include_router(bookings.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(batch_import.router, prefix="/api")
app.include_router(payments.router, prefix="/api")     
app.include_router(reviews.router, prefix="/api")  
app.include_router(import_errors.router, prefix="/api")


@app.get("/")
def read_root():
    """Корневой endpoint"""
    return {
        "message": "Welcome to Car Pooling System API",
        "docs": "/api/docs",
        "version": "1.0.0"
    }


@app.get("/health")
def health_check():
    """Health check endpoint для мониторинга"""
    return {"status": "healthy", "service": "car-pooling-api"}