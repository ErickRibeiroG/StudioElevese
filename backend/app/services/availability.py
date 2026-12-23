"""Cálculo dos horários disponíveis para agendamento.

Funções puras: não acessam banco nem relógio. Quem chama busca os dados
(horário de atendimento, bloqueios, agendamentos) e informa o "agora".
Isso deixa a regra mais importante do sistema fácil de testar.

Regras:
- Os horários de início seguem uma grade (ex.: a cada 15 min) a partir do início
  de cada janela de atendimento.
- O atendimento inteiro precisa caber na janela (não pode passar do fechamento).
- Não pode sobrepor agendamentos existentes nem bloqueios (folga, feriado...).
- O `buffer` é um intervalo de folga antes e depois de cada agendamento existente
  (limpeza, atraso). Não se aplica aos bloqueios nem ao fechamento.
- Respeita a antecedência mínima e o limite de dias à frente.
- Intervalos são semiabertos [início, fim): um atendimento pode começar exatamente
  quando o anterior termina.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class WorkingWindow:
    """Uma janela de atendimento semanal. Ex.: terça, 09:00–12:00."""

    weekday: int  # 0 = segunda ... 6 = domingo (date.weekday())
    start: time
    end: time


@dataclass(frozen=True, slots=True)
class Interval:
    """Período ocupado. As datas precisam ter fuso (aware)."""

    start: datetime
    end: datetime

    def overlaps(self, other: "Interval") -> bool:
        return self.start < other.end and other.start < self.end


@dataclass(frozen=True, slots=True)
class BookingRules:
    timezone: ZoneInfo
    slot_step: timedelta = timedelta(minutes=15)
    buffer: timedelta = timedelta(0)
    min_advance: timedelta = timedelta(hours=2)
    max_advance_days: int = 30


def _require_aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} precisa ter fuso horário (datetime aware).")


def _to_utc(interval: Interval) -> Interval:
    return Interval(interval.start.astimezone(UTC), interval.end.astimezone(UTC))


def available_slots(
    *,
    date_from: date,
    date_to: date,
    duration: timedelta,
    working_hours: Iterable[WorkingWindow],
    appointments: Iterable[Interval],
    blocks: Iterable[Interval],
    rules: BookingRules,
    now: datetime,
) -> list[datetime]:
    """Lista os horários de início livres entre `date_from` e `date_to` (inclusive).

    `date_from`/`date_to` são dias no fuso do salão. Os horários retornados também
    vêm no fuso do salão, em ordem crescente.
    """
    if duration <= timedelta(0):
        raise ValueError("A duração precisa ser positiva.")
    if rules.slot_step <= timedelta(0):
        raise ValueError("O passo da grade precisa ser positivo.")
    _require_aware(now, "now")

    tz = rules.timezone
    earliest_start = now.astimezone(UTC) + rules.min_advance
    last_day = min(date_to, now.astimezone(tz).date() + timedelta(days=rules.max_advance_days))

    # Comparações sempre em UTC, para não depender do fuso de quem montou cada data.
    busy: list[Interval] = []
    for appt in appointments:
        _require_aware(appt.start, "appointment.start")
        busy.append(_to_utc(Interval(appt.start - rules.buffer, appt.end + rules.buffer)))
    for block in blocks:
        _require_aware(block.start, "block.start")
        busy.append(_to_utc(block))

    windows_by_weekday: dict[int, list[WorkingWindow]] = {}
    for window in working_hours:
        windows_by_weekday.setdefault(window.weekday, []).append(window)

    slots: set[datetime] = set()
    day = date_from
    while day <= last_day:
        for window in windows_by_weekday.get(day.weekday(), []):
            window_end = datetime.combine(day, window.end, tzinfo=tz)
            start = datetime.combine(day, window.start, tzinfo=tz)
            while start + duration <= window_end:
                candidate = _to_utc(Interval(start, start + duration))
                if candidate.start >= earliest_start and not any(
                    candidate.overlaps(b) for b in busy
                ):
                    slots.add(start)
                start += rules.slot_step
        day += timedelta(days=1)

    return sorted(slots)


def is_slot_available(
    *,
    start: datetime,
    duration: timedelta,
    working_hours: Sequence[WorkingWindow],
    appointments: Sequence[Interval],
    blocks: Sequence[Interval],
    rules: BookingRules,
    now: datetime,
) -> bool:
    """Revalida um horário escolhido pela cliente. Usado na hora de gravar o agendamento."""
    _require_aware(start, "start")
    day = start.astimezone(rules.timezone).date()
    slots = available_slots(
        date_from=day,
        date_to=day,
        duration=duration,
        working_hours=working_hours,
        appointments=appointments,
        blocks=blocks,
        rules=rules,
        now=now,
    )
    # Datas aware com fusos diferentes são comparadas pelo instante (UTC).
    return start in slots
