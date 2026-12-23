import { useAvailability, useServices } from "../../api/queries.ts";
import { formatDayLong, formatDuration, formatPrice, formatTime } from "../../lib/format.ts";
import type { useBookingState } from "./useBookingState.ts";

export function SummaryStep({ booking }: { booking: ReturnType<typeof useBookingState> }) {
  const services = useServices();
  const availability = useAvailability(booking.services);
  const slot = booking.slot ?? "";

  const selected = new Set(booking.services);
  const chosen = services.data?.filter((s) => selected.has(s.id)) ?? [];
  const totalMinutes = chosen.reduce((sum, s) => sum + s.duration_min, 0);
  const totalCents = chosen.reduce((sum, s) => sum + s.price_cents, 0);
  const timezone = availability.data?.timezone ?? "America/Sao_Paulo";
  const day = availability.data?.days.find((d) => d.slots.includes(slot));
  // Os horários são recarregados de tempos em tempos: alguém pode ter ocupado este.
  const stillFree = availability.isPending || day !== undefined;

  return (
    <>
      <h1 className="font-serif text-2xl text-rose-950">Confira seu agendamento</h1>

      <div className="mt-5 rounded-2xl border border-stone-200 bg-white p-5 shadow-sm">
        <p className="text-sm text-stone-500">Quando</p>
        <p className="mt-0.5 font-medium text-stone-900">
          {day ? formatDayLong(day.date) : "…"}
        </p>
        <p className="text-stone-700">
          {formatTime(slot, timezone)} às {formatTime(slot, timezone, totalMinutes)}
          <span className="text-stone-500"> · {formatDuration(totalMinutes)}</span>
        </p>
        <button
          type="button"
          onClick={() => booking.update({ step: 2 })}
          className="mt-1 text-sm text-rose-900 underline underline-offset-4"
        >
          Trocar horário
        </button>

        <hr className="my-4 border-stone-200" />

        <p className="text-sm text-stone-500">Serviços</p>
        <ul className="mt-1 space-y-1">
          {chosen.map((service) => (
            <li key={service.id} className="flex justify-between gap-4 text-stone-800">
              <span>{service.name}</span>
              <span>{formatPrice(service.price_cents)}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 flex justify-between gap-4 border-t border-stone-200 pt-3 font-medium text-stone-900">
          <span>Total</span>
          <span>{formatPrice(totalCents)}</span>
        </p>
        <p className="mt-1 text-xs text-stone-500">Pagamento no estúdio.</p>
      </div>

      {!stillFree && (
        <div role="alert" className="mt-4 rounded-2xl border border-amber-200 bg-amber-50 p-4">
          <p className="text-amber-950">Esse horário acabou de ser ocupado.</p>
          <button
            type="button"
            onClick={() => booking.update({ slot: null, step: 2 })}
            className="mt-2 text-sm font-medium text-amber-950 underline underline-offset-4"
          >
            Escolher outro horário
          </button>
        </div>
      )}

      <button
        type="button"
        disabled
        className="mt-6 w-full rounded-full bg-stone-300 px-6 py-3 font-medium text-white"
      >
        Confirmar agendamento
      </button>
      <p className="mt-2 text-center text-sm text-stone-500">
        A confirmação online chega em breve.
      </p>
    </>
  );
}
