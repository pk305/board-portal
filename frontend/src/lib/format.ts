import { format, formatDistanceToNowStrict, parseISO } from "date-fns";

/** "12 November 2026" (house style, ISO 8601 input). */
export const fmtDate = (iso?: string | null) => (iso ? format(parseISO(iso), "d MMMM yyyy") : "—");
export const fmtDateShort = (iso?: string | null) => (iso ? format(parseISO(iso), "d MMM yyyy") : "—");
export const fmtDateTime = (iso?: string | null) => (iso ? format(parseISO(iso), "d MMM yyyy, HH:mm") : "—");
export const fmtTime = (iso?: string | null) => (iso ? format(parseISO(iso), "HH:mm") : "—");
export const fromNow = (iso?: string | null) => (iso ? formatDistanceToNowStrict(parseISO(iso), { addSuffix: true }) : "—");

/** "KES 1,250,000" - ISO 4217 code before the amount. Decimals arrive as strings. */
export function fmtMoney(amount?: string | number | null, currency = "KES", compact = false) {
  if (amount === null || amount === undefined || amount === "") return "—";
  const n = typeof amount === "string" ? Number(amount) : amount;
  const body = new Intl.NumberFormat("en-GB", {
    maximumFractionDigits: compact ? 1 : 0,
    notation: compact ? "compact" : "standard",
  }).format(n);
  return `${currency} ${body}`;
}

export const fmtPct = (v?: string | number | null, digits = 1) =>
  v === null || v === undefined ? "—" : `${Number(v).toFixed(digits)}%`;

export const humanize = (s?: string | null) =>
  s ? s.toLowerCase().replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()) : "";
