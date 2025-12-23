from app.routers.users import router as users_router
from app.routers.cars import router as cars_router
from app.routers.addresses import router as addresses_router
from app.routers.trips import router as trips_router
from app.routers.bookings import router as bookings_router
from app.routers.payments import router as payments_router     # Добавьте эту строку
from app.routers.reviews import router as reviews_router       # Добавьте эту строку
from app.routers.reports import router as reports_router
from app.routers.batch_import import router as batch_import_router

__all__ = [
    "users_router",
    "cars_router",
    "addresses_router",
    "trips_router",
    "bookings_router",
    "payments_router",     # Добавьте
    "reviews_router",      # Добавьте
    "reports_router",
    "batch_import_router"
]