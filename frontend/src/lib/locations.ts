import type { Location } from "@/lib/types";

/**
 * Tamatem is the Arab world's mobile-gaming home, so the two storefront
 * regions get a bit of local pride: a flag and a full name. Kept in one
 * place so the card, detail, receipt, and filter all stay in sync.
 */
export const LOCATIONS: Record<Location, { flag: string; label: string; short: string }> = {
  JO: { flag: "🇯🇴", label: "Jordan", short: "JO" },
  SA: { flag: "🇸🇦", label: "Saudi Arabia", short: "SA" },
};

export function locationLabel(location: Location): string {
  const meta = LOCATIONS[location];
  return `${meta.flag} ${meta.label}`;
}
