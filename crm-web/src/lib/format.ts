export const DASH = '—';

export function money(v: number | null | undefined): string {
  if (v === null || v === undefined) return DASH;
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(v);
}

export function budget(min: number | null, max: number | null): string {
  if (min === null && max === null) return DASH;
  if (min !== null && max !== null) return `${money(min)} – ${money(max)}`;
  if (max !== null) return `Up to ${money(max)}`;
  return `From ${money(min)}`;
}

export function dateTime(iso: string | null | undefined): string {
  if (!iso) return DASH;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return DASH;
  return d.toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' });
}

export function dateOnly(iso: string | null | undefined): string {
  if (!iso) return DASH;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return DASH;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

export function orDash(v: string | number | null | undefined): string {
  return v === null || v === undefined || v === '' ? DASH : String(v);
}

export function isUpcoming(startIso: string | null, now = Date.now()): boolean {
  if (!startIso) return false;
  const t = new Date(startIso).getTime();
  return !Number.isNaN(t) && t >= now;
}

export function titleCase(s: string): string {
  return s.replace(/[_-]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}
