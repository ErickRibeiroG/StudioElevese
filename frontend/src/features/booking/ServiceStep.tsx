import { useServices } from "../../api/queries.ts";
import { ErrorMessage, SkeletonList } from "../../components/feedback.tsx";
import { formatDuration, formatPrice } from "../../lib/format.ts";
import type { useBookingState } from "./useBookingState.ts";

export function ServiceStep({ booking }: { booking: ReturnType<typeof useBookingState> }) {
  const services = useServices();
  const selected = new Set(booking.services);
  const chosen = services.data?.filter((s) => selected.has(s.id)) ?? [];
  const totalMinutes = chosen.reduce((sum, s) => sum + s.duration_min, 0);
  const totalCents = chosen.reduce((sum, s) => sum + s.price_cents, 0);

  function toggle(id: string) {
    const next = selected.has(id)
      ? booking.services.filter((s) => s !== id)
      : [...booking.services, id];
    // Mudou o serviço, muda a duração: o horário escolhido antes deixa de valer.
    booking.update({ services: next, slot: null }, { replace: true });
  }

  return (
    <>
      <h1 className="font-serif text-2xl text-rose-950">O que você vai fazer?</h1>
      <p className="mt-1 text-sm text-stone-600">Pode escolher mais de um serviço.</p>

      <div className="mt-5">
        {services.isPending && <SkeletonList />}
        {services.isError && (
          <ErrorMessage error={services.error} onRetry={() => services.refetch()} />
        )}
        <ul className="space-y-3">
          {services.data?.map((service) => {
            const isSelected = selected.has(service.id);
            return (
              <li key={service.id}>
                <button
                  type="button"
                  role="checkbox"
                  aria-checked={isSelected}
                  onClick={() => toggle(service.id)}
                  className={`flex w-full items-center gap-4 rounded-2xl border bg-white p-4 text-left shadow-sm transition ${
                    isSelected
                      ? "border-rose-900 ring-1 ring-rose-900"
                      : "border-stone-200 hover:border-rose-300"
                  }`}
                >
                  <span
                    aria-hidden
                    className={`flex size-5 shrink-0 items-center justify-center rounded-md border text-xs ${
                      isSelected
                        ? "border-rose-900 bg-rose-900 text-white"
                        : "border-stone-300 bg-white"
                    }`}
                  >
                    {isSelected && "✓"}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium text-stone-900">{service.name}</span>
                    <span className="block text-sm text-stone-500">
                      {formatDuration(service.duration_min)}
                    </span>
                  </span>
                  <span className="font-medium text-rose-950">
                    {formatPrice(service.price_cents)}
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      </div>

      <div className="fixed inset-x-0 bottom-0 border-t border-stone-200 bg-white">
        <div className="mx-auto flex max-w-2xl items-center gap-4 px-4 py-3">
          <div className="min-w-0 flex-1 text-sm">
            {chosen.length === 0 ? (
              <span className="text-stone-500">Nenhum serviço escolhido</span>
            ) : (
              <>
                <span className="block font-medium text-stone-900">
                  {formatPrice(totalCents)}
                </span>
                <span className="text-stone-500">
                  {chosen.length} {chosen.length === 1 ? "serviço" : "serviços"} ·{" "}
                  {formatDuration(totalMinutes)}
                </span>
              </>
            )}
          </div>
          <button
            type="button"
            disabled={chosen.length === 0}
            onClick={() => booking.update({ step: 2 })}
            className="rounded-full bg-rose-900 px-6 py-3 font-medium text-white hover:bg-rose-800 disabled:cursor-not-allowed disabled:bg-stone-300"
          >
            Escolher horário
          </button>
        </div>
      </div>
    </>
  );
}
