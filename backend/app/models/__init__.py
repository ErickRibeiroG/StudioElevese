# Importar todos os modelos aqui garante que o Alembic enxergue todas as tabelas.
from app.models.base import Base
from app.models.catalog import Professional, Service
from app.models.enums import AppointmentStatus, CreatedBy, UserRole
from app.models.schedule import (
    Appointment,
    AppointmentService,
    SalonSettings,
    TimeOff,
    WorkingHours,
)
from app.models.user import RefreshToken, User

__all__ = [
    "Appointment",
    "AppointmentService",
    "AppointmentStatus",
    "Base",
    "CreatedBy",
    "Professional",
    "RefreshToken",
    "SalonSettings",
    "Service",
    "TimeOff",
    "User",
    "UserRole",
    "WorkingHours",
]
