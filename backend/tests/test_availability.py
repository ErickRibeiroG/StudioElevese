from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.services.availability import (
    BookingRules,
    Interval,
    WorkingWindow,
    available_slots,
    is_slot_available,
)

TZ = ZoneInfo("America/Sao_Paulo")
SUNDAY = date(2027, 1, 3)
MONDAY = date(2027, 1, 4)
TUESDAY = date(2027, 1, 5)
NOW = datetime(2027, 1, 1, 8, 0, tzinfo=TZ)  # sexta-feira anterior, longe dos limites
RULES = BookingRules(timezone=TZ)

MORNING = [WorkingWindow(weekday=0, start=time(9), end=time(12))]
AFTERNOON = [WorkingWindow(weekday=0, start=time(13), end=time(18))]


def at(hour: int, minute: int = 0, day: date = MONDAY) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=TZ)


def busy(start: datetime, end: datetime) -> Interval:
    return Interval(start, end)


def slots(
    minutes: int,
    windows: list[WorkingWindow],
    *,
    appointments: list[Interval] | None = None,
    blocks: list[Interval] | None = None,
    rules: BookingRules = RULES,
    now: datetime = NOW,
    date_from: date = MONDAY,
    date_to: date = MONDAY,
) -> list[datetime]:
    return available_slots(
        date_from=date_from,
        date_to=date_to,
        duration=timedelta(minutes=minutes),
        working_hours=windows,
        appointments=appointments or [],
        blocks=blocks or [],
        rules=rules,
        now=now,
    )


def test_datas_de_referencia() -> None:
    assert MONDAY.weekday() == 0
    assert SUNDAY.weekday() == 6


def test_grade_de_15_em_15_minutos() -> None:
    result = slots(60, MORNING)
    assert result[0] == at(9)
    assert result[-1] == at(11)
    assert len(result) == 9  # 09:00, 09:15, ..., 11:00


def test_servico_nao_pode_passar_do_fechamento() -> None:
    assert slots(90, MORNING)[-1] == at(10, 30)


def test_intervalo_de_almoco() -> None:
    result = slots(60, MORNING + AFTERNOON)
    assert at(11) in result
    assert at(11, 15) not in result  # terminaria 12:15, dentro do almoço
    assert at(12) not in result
    assert at(12, 30) not in result
    assert at(13) in result


def test_agendamento_existente_bloqueia_sobreposicao() -> None:
    result = slots(60, MORNING, appointments=[busy(at(10), at(11))])
    assert at(9) in result  # termina exatamente quando o outro começa
    assert at(9, 15) not in result
    assert at(10, 45) not in result
    assert at(11) in result  # começa exatamente quando o outro termina


def test_buffer_antes_e_depois_de_agendamentos() -> None:
    rules = BookingRules(timezone=TZ, buffer=timedelta(minutes=15))
    windows = [WorkingWindow(weekday=0, start=time(8), end=time(12))]
    result = slots(60, windows, appointments=[busy(at(10), at(11))], rules=rules)
    assert at(8, 45) in result  # termina 09:45, respeita a folga de 15 min
    assert at(9) not in result
    assert at(11) not in result
    assert at(11, 15) not in result  # terminaria 12:15, depois do fechamento
    assert at(10, 45) not in result


def test_buffer_nao_se_aplica_a_bloqueios_nem_ao_fechamento() -> None:
    rules = BookingRules(timezone=TZ, buffer=timedelta(minutes=15))
    result = slots(60, MORNING, blocks=[busy(at(10), at(11))], rules=rules)
    assert at(9) in result
    assert at(11) in result


def test_bloqueio_de_dia_inteiro() -> None:
    folga = busy(at(0), at(0, day=TUESDAY))
    assert slots(60, MORNING + AFTERNOON, blocks=[folga]) == []


def test_bloqueio_parcial() -> None:
    result = slots(60, AFTERNOON, blocks=[busy(at(14), at(16))])
    assert at(13) in result
    assert at(13, 15) not in result
    assert at(15, 45) not in result
    assert at(16) in result


def test_antecedencia_minima() -> None:
    all_day = [WorkingWindow(weekday=0, start=time(9), end=time(18))]
    result = slots(60, all_day, now=at(9, 10))  # mínimo de 2h => a partir de 11:10
    assert result[0] == at(11, 15)
    assert result[-1] == at(17)


def test_antecedencia_minima_perto_do_fechamento() -> None:
    # 09:10 + 2h = 11:10; o próximo horário da grade (11:15) já passaria das 12:00.
    assert slots(60, MORNING, now=at(9, 10)) == []


def test_horarios_passados_nao_aparecem() -> None:
    assert slots(60, MORNING, now=at(20)) == []


def test_limite_de_dias_a_frente() -> None:
    rules = BookingRules(timezone=TZ, max_advance_days=3)  # sexta + 3 = segunda
    windows = [
        WorkingWindow(weekday=0, start=time(9), end=time(12)),
        WorkingWindow(weekday=1, start=time(9), end=time(12)),
    ]
    result = slots(60, windows, rules=rules, date_from=MONDAY, date_to=TUESDAY)
    assert result
    assert {start.date() for start in result} == {MONDAY}


def test_dia_sem_atendimento() -> None:
    assert slots(60, MORNING, date_from=SUNDAY, date_to=SUNDAY) == []


def test_varios_dias_em_ordem() -> None:
    windows = [
        WorkingWindow(weekday=1, start=time(9), end=time(12)),
        WorkingWindow(weekday=0, start=time(9), end=time(12)),
    ]
    result = slots(60, windows, date_from=MONDAY, date_to=TUESDAY)
    assert result == sorted(result)
    assert result[0] == at(9)
    assert result[-1] == at(11, day=TUESDAY)


def test_agendamentos_vindos_do_banco_em_utc() -> None:
    # 13:00–14:00 UTC = 10:00–11:00 em São Paulo (UTC-3)
    appt = busy(datetime(2027, 1, 4, 13, 0, tzinfo=UTC), datetime(2027, 1, 4, 14, 0, tzinfo=UTC))
    result = slots(60, MORNING, appointments=[appt])
    assert at(9) in result
    assert at(10) not in result
    assert at(11) in result


def test_horarios_retornados_no_fuso_do_salao() -> None:
    first = slots(60, MORNING)[0]
    assert first.utcoffset() == timedelta(hours=-3)
    assert first.isoformat() == "2027-01-04T09:00:00-03:00"


def test_is_slot_available() -> None:
    kwargs = dict(
        duration=timedelta(minutes=60),
        working_hours=MORNING,
        appointments=[busy(at(10), at(11))],
        blocks=[],
        rules=RULES,
        now=NOW,
    )
    assert is_slot_available(start=at(9), **kwargs)
    assert is_slot_available(start=datetime(2027, 1, 4, 12, 0, tzinfo=UTC), **kwargs)  # 09:00 local
    assert not is_slot_available(start=at(9, 5), **kwargs)  # fora da grade
    assert not is_slot_available(start=at(9, 30), **kwargs)  # sobrepõe agendamento
    assert not is_slot_available(start=at(9, day=SUNDAY), **kwargs)  # dia fechado


def test_validacoes() -> None:
    with pytest.raises(ValueError):
        slots(0, MORNING)
    with pytest.raises(ValueError):
        slots(60, MORNING, now=datetime(2027, 1, 1, 8, 0))  # sem fuso
    with pytest.raises(ValueError):
        slots(60, MORNING, appointments=[Interval(datetime(2027, 1, 4, 10), at(11))])
