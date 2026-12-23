"""Formatos de resposta das rotas públicas (sem login)."""

import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ServiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    duration_min: int
    price_cents: int = Field(description="Preço em centavos (3500 = R$ 35,00).")
    image_url: str | None


class AvailabilityDay(BaseModel):
    date: dt.date
    slots: list[dt.datetime] = Field(
        description="Horários de início livres, no fuso do salão (ex.: 2027-01-04T09:00:00-03:00)."
    )


class AvailabilityOut(BaseModel):
    timezone: str
    duration_min: int = Field(description="Duração somada dos serviços escolhidos.")
    days: list[AvailabilityDay] = Field(
        description="Um item por dia do período, em ordem. Dia fechado ou lotado vem sem horários."
    )
