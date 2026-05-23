import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatPct(n: number | undefined | null) {
  if (n === undefined || n === null || Number.isNaN(n)) return "—";
  const v = Number(n).toFixed(2);
  return `${n > 0 ? "+" : ""}${v}%`;
}

export function formatPrice(n: number | undefined | null, currency = "USD") {
  if (n === undefined || n === null || Number.isNaN(n)) return "—";
  const symbol = currency === "INR" ? "₹" : currency === "USD" ? "$" : "";
  return `${symbol}${Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}
