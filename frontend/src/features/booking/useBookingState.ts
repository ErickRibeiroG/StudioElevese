import { useSearchParams } from "react-router";

export type Step = 1 | 2 | 3;

interface Changes {
  services?: string[];
  slot?: string | null;
  step?: Step;
}

/**
 * Estado do agendamento guardado no endereço (?servicos=...&horario=...&passo=2).
 * Assim o botão "voltar" do celular volta um passo, e recarregar a página não perde nada.
 */
export function useBookingState() {
  const [params, setParams] = useSearchParams();

  const services = (params.get("servicos") ?? "").split(",").filter(Boolean);
  const slot = params.get("horario");
  const requested = Number(params.get("passo")) || 1;

  // Não deixa pular etapas: sem serviço fica no passo 1, sem horário no máximo no 2.
  let step: Step = 1;
  if (services.length > 0 && requested >= 2) step = 2;
  if (step === 2 && slot && requested >= 3) step = 3;

  function update(changes: Changes, { replace = false } = {}) {
    const next = new URLSearchParams(params);
    if (changes.services !== undefined) {
      if (changes.services.length) next.set("servicos", changes.services.join(","));
      else next.delete("servicos");
    }
    if (changes.slot !== undefined) {
      if (changes.slot) next.set("horario", changes.slot);
      else next.delete("horario");
    }
    if (changes.step !== undefined) {
      if (changes.step > 1) next.set("passo", String(changes.step));
      else next.delete("passo");
    }
    setParams(next, { replace });
  }

  return { services, slot, step, update };
}
