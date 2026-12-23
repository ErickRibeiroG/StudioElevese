import { useEffect } from "react";

import { ServiceStep } from "./ServiceStep.tsx";
import { SlotStep } from "./SlotStep.tsx";
import { SummaryStep } from "./SummaryStep.tsx";
import { type Step, useBookingState } from "./useBookingState.ts";

const STEPS: { step: Step; label: string }[] = [
  { step: 1, label: "Serviços" },
  { step: 2, label: "Horário" },
  { step: 3, label: "Confirmar" },
];

export function BookingPage() {
  const booking = useBookingState();

  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [booking.step]);

  return (
    <div className="py-6">
      <ol className="mb-6 flex items-center gap-2 text-sm" aria-label="Etapas do agendamento">
        {STEPS.map(({ step, label }) => {
          const current = step === booking.step;
          const done = step < booking.step;
          return (
            <li key={step} className="flex flex-1 items-center gap-2">
              <span
                aria-current={current ? "step" : undefined}
                className={`flex size-6 shrink-0 items-center justify-center rounded-full text-xs font-medium ${
                  current || done ? "bg-rose-900 text-white" : "bg-stone-200 text-stone-600"
                }`}
              >
                {done ? "✓" : step}
              </span>
              <span className={current ? "font-medium text-rose-950" : "text-stone-500"}>
                {label}
              </span>
            </li>
          );
        })}
      </ol>

      {booking.step === 1 && <ServiceStep booking={booking} />}
      {booking.step === 2 && <SlotStep booking={booking} />}
      {booking.step === 3 && <SummaryStep booking={booking} />}
    </div>
  );
}
