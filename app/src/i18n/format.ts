// Plain numbers shown outside mathematical notation (axes, statistics page).
// Mathematical notation itself is produced by the core printer.
const formatters = new Map<number, Intl.NumberFormat>();

export function formatNumber(value: number, maxDecimals = 2): string {
  let formatter = formatters.get(maxDecimals);
  if (!formatter) {
    formatter = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: maxDecimals });
    formatters.set(maxDecimals, formatter);
  }
  return formatter.format(value);
}

const DAY = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short" });
const DAY_TIME = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

/** A date as "14 déc.", or "14 déc., 09:30" with the time. */
export function formatDate(time: number, withTime = false): string {
  return (withTime ? DAY_TIME : DAY).format(time);
}

/** A share between 0 and 1 as a whole percentage, without the sign. */
export const percent = (share: number): number => Math.round(share * 100);
