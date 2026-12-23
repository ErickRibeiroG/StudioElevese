import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_column, in_enum, uuid_pk
from app.models.enums import UserRole


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint(in_enum("role", UserRole), name="role"),)

    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(120))
    # Formato E.164, ex.: +5511987654321
    phone: Mapped[str] = mapped_column(String(20), unique=True)
    role: Mapped[str] = mapped_column(
        String(10), default=UserRole.CLIENT.value, server_default=UserRole.CLIENT.value
    )
    created_at: Mapped[datetime] = created_at_column()


class RefreshToken(Base):
    """Sessões de login. Guardamos só o hash do token, nunca o token em si."""

    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = uuid_pk()
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = created_at_column()
