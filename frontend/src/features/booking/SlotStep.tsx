import { useState } from "react";

import { useAvailability } from "../../api/queries.ts";
import { ErrorMessage } from "../../components/feedback.tsx";
import { dayParts, formatDayLong, formatDuration, formatTime } from "../../lib/format.ts";
import type { useBookingState } from "./useBookingState.ts";

const PERIODS = [
  { label: "Manhã", from: 0, to: 12 },
  { label: "Tarde", from: 12, to: 18 },
  { label: "Noite", from: 18, to: 24 },
];

export function SlotStep({ booking }: { booking: ReturnType<typeof useBookingState> }) {
  const availability = useAvailability(booking.services);
  const [chosenDay, setChosenDay] = useState<string | null>(null);

  const days = availability.data?.days ?? [];
  const timezone = availability.data?.timezone ?? "America/Sao_Paulo";
  // O dia mostrado: o que a cliente tocou, senão o do horário já escolhido, senão o primeiro livre.
  const slotDay = days.find((d) => booking.slot && d.slots.includes(booking.slot))?.date;
  const activeDay =
    chosenDay ?? slotDay ?? days.find((d) => d.slots.length > 0)?.date ?? days[0]?.date;
  const slots = days.find((d) => d.date === activeDay)?.slots ?? [];
  const hasAnySlot = days.some((d) => d.slots.length > 0);

  return (
    <>
      <div className="flex items-baseline justify-between gap-4">
        <h1 className="font-serif text-2xl text-rose-950">Escolha o horário</h1>
        <button
          type="button"
          onClick={() => booking.update({ step: 1 })}
          className="text-sm text-rose-900 underline underline-offset-4"
        >
          Trocar serviço
        </button>
      </div>
      {availability.data && (
        <p className="mt-1 text-sm text-stone-600">
          Duração total: {formatDuration(availability.data.duration_min)}
        </p>
      )}

      {availability.isPending && (
        <div className="mt-6 space-y-4" aria-busy="true" aria-label="Carregando horários">
          <div className="h-20 animate-pulse rounded-2xl bg-stone-200/70" />
          <div className="h-40 animate-pulse rounded-2xl bg-stone-200/70" />
        </div>
      )}
      {availability.isError && (
        <div className="mt-6">
          <ErrorMessage error={availability.error} onRetry={() => availability.refetch()} />
        </div>
      )}

      {availability.data && !hasAnySlot && (
        <p className="mt-6 rounded-2xl bg-white p-4 text-stone-700 shadow-sm">
          Não há horários livres para esses serviços nos próximos dias.
        </p>
      )}

      {availability.data && hasAnySlot && activeDay && (
        <>
          <div
            className="-mx-4 mt-5 flex snap-x scroll-px-4 gap-2 overflow-x-auto px-4 pb-2"
            role="listbox"
            aria-label="Dias"
          >
            {days.map((day) => {
              const parts = dayParts(day.date);
              const selected = day.date === activeDay;
              const empty = day.slots.length === 0;
              return (
                <button
                  key={day.date}
                  type="button"
                  role="option"
                  aria-selected={selected}
                  aria-label={`${formatDayLong(day.date)}${empty ? ", sem horários" : ""}`}
                  disabled={empty}
                  onClick={() => setChosenDay(day.date)}
                  className={`flex w-14 shrink-0 snap-start flex-col items-center rounded-2xl border py-2 text-sm transition ${
                    selected
                      ? "border-rose-900 bg-rose-900 text-white"
                      : empty
                        ? "border-transparent text-stone-300"
                        : "border-stone-200 bg-white text-stone-700 hover:border-rose-300"
                  }`}
                >
                  <span className="text-xs capitalize">{parts.weekday}</span>
                  <span className="text-lg font-medium leading-tight">{parts.day}</span>
                  <span className="text-xs">{parts.month}</span>
                </button>
              );
            })}
          </div>

          <h2 className="mt-5 font-medium text-stone-900">
            {formatDayLong(activeDay)}
          </h2>
          {PERIODS.map((period) => {
            const inPeriod = slots.filter((slot) => {
              const hour = Number(formatTime(slot, timezone).slice(0, 2));
              return hour >= period.from && hour < period.to;
            });
            if (inPeriod.length === 0) return null;
            return (
              <section key={period.label} className="mt-4">
                <h3 className="mb-2 text-sm text-stone-500">{period.label}</h3>
                <div className="grid grid-cols-4 gap-2 sm:grid-cols-6">
                  {inPeriod.map((slot) => (
                    <button
                      key={slot}
                      type="button"
                      onClick={() => booking.update({ slot, step: 3 })}
                      className={`rounded-xl border py-2.5 text-sm font-medium transition ${
                        slot === booking.slot
                          ? "border-rose-900 bg-rose-900 text-white"
                          : "border-stone-200 bg-white text-stone-800 hover:border-rose-300"
                      }`}
                    >
                      {formatTime(slot, timezone)}
                    </button>
                  ))}
                </div>
              </section>
            );
          })}
        </>
      )}
    </>
  );
}
