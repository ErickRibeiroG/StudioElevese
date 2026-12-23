const currency = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });

/** 3500 -> "R$ 35,00" */
export function formatPrice(cents: number): string {
  return currency.format(cents / 100);
}

/** 45 -> "45 min", 60 -> "1h", 90 -> "1h30" */
export function formatDuration(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (hours === 0) return `${rest} min`;
  return rest === 0 ? `${hours}h` : `${hours}h${String(rest).padStart(2, "0")}`;
}

// Dias chegam como "2027-01-04" (já no calendário do salão). Formatamos em UTC
// para o fuso do celular da cliente nunca mudar o dia.
function dayToDate(day: string): Date {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, date));
}

const weekdayShort = new Intl.DateTimeFormat("pt-BR", { weekday: "short", timeZone: "UTC" });
const monthShort = new Intl.DateTimeFormat("pt-BR", { month: "short", timeZone: "UTC" });
const dayLong = new Intl.DateTimeFormat("pt-BR", {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
});

/** "2027-01-04" -> { weekday: "seg", day: "4", month: "jan" } */
export function dayParts(day: string) {
  const date = dayToDate(day);
  return {
    weekday: weekdayShort.format(date).replace(".", ""),
    day: String(date.getUTCDate()),
    month: monthShort.format(date).replace(".", ""),
  };
}

/** "2027-01-04" -> "Segunda-feira, 4 de janeiro" */
export function formatDayLong(day: string): string {
  const text = dayLong.format(dayToDate(day));
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** Horário no fuso do salão: "2027-01-04T09:00:00-03:00" -> "09:00" */
export function formatTime(iso: string, timeZone: string, addMinutes = 0): string {
  const date = new Date(new Date(iso).getTime() + addMinutes * 60_000);
  return new Intl.DateTimeFormat("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    timeZone,
  }).format(date);
}
