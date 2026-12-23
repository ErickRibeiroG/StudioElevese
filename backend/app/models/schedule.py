import uuid
from datetime import datetime, time

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
    func,
    literal_column,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_column, in_enum, uuid_pk
from app.models.enums import AppointmentStatus, CreatedBy


class WorkingHours(Base):
    """Horário de atendimento semanal. Várias linhas no mesmo dia = intervalo (ex.: almoço)."""

    __tablename__ = "working_hours"
    __table_args__ = (
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_range"),
        CheckConstraint("start_time < end_time", name="time_order"),
        Index("ix_working_hours_professional_weekday", "professional_id", "weekday"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    professional_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("professionals.id", ondelete="CASCADE")
    )
    # 0 = segunda-feira ... 6 = domingo (mesma convenção do Python: date.weekday()).
    weekday: Mapped[int] = mapped_column(SmallInteger)
    start_time: Mapped[time]
    end_time: Mapped[time]


class TimeOff(Base):
    """Bloqueio pontual na agenda: folga, feriado, compromisso."""

    __tablename__ = "time_off"
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="time_order"),
        Index("ix_time_off_professional_starts", "professional_id", "starts_at"),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    professional_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("professionals.id", ondelete="CASCADE")
    )
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    reason: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = created_at_column()


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="time_order"),
        CheckConstraint(in_enum("status", AppointmentStatus), name="status"),
        CheckConstraint(in_enum("created_by", CreatedBy), name="created_by"),
        Index("ix_appointments_professional_starts", "professional_id", "starts_at"),
        # Garantia final contra horário duplicado: o próprio Postgres recusa dois
        # agendamentos (não cancelados) da mesma profissional que se sobreponham.
        # Intervalo "[)": um agendamento pode começar exatamente quando o outro termina.
        ExcludeConstraint(
            (literal_column("professional_id"), "="),
            (func.tstzrange(literal_column("starts_at"), literal_column("ends_at"), "[)"), "&&"),
            name="appointments_no_overlap",
            using="gist",
            where=text("status <> 'cancelled'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk()
    client_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    professional_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("professionals.id"))
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(
        String(20),
        default=AppointmentStatus.CONFIRMED.value,
        server_default=AppointmentStatus.CONFIRMED.value,
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = created_at_column()
    cancelled_at: Mapped[datetime | None]

    services: Mapped[list["AppointmentService"]] = relationship(
        back_populates="appointment", cascade="all, delete-orphan", lazy="selectin"
    )


class AppointmentService(Base):
    """Serviços de um agendamento, com preço e duração copiados no momento da marcação."""

    __tablename__ = "appointment_services"

    appointment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("appointments.id", ondelete="CASCADE"), primary_key=True
    )
    service_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT"), primary_key=True
    )
    price_cents: Mapped[int]
    duration_min: Mapped[int]

    appointment: Mapped[Appointment] = relationship(back_populates="services")


class SalonSettings(Base):
    """Configurações do salão. Tabela de linha única (id sempre 1)."""

    __tablename__ = "salon_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="single_row"),
        CheckConstraint("slot_step_min > 0", name="slot_step_positive"),
        CheckConstraint("buffer_min >= 0", name="buffer_not_negative"),
    )

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, default=1)
    salon_name: Mapped[str] = mapped_column(
        String(120), default="Studio Elevese", server_default="Studio Elevese"
    )
    timezone: Mapped[str] = mapped_column(
        String(64), default="America/Sao_Paulo", server_default="America/Sao_Paulo"
    )
    slot_step_min: Mapped[int] = mapped_column(default=15, server_default="15")
    buffer_min: Mapped[int] = mapped_column(default=0, server_default="0")
    min_advance_hours: Mapped[int] = mapped_column(default=2, server_default="2")
    max_advance_days: Mapped[int] = mapped_column(default=30, server_default="30")
    cancel_limit_hours: Mapped[int] = mapped_column(default=12, server_default="12")
    # Número do WhatsApp do salão (E.164), usado nos links wa.me.
    salon_whatsapp: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
