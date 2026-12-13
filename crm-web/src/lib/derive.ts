/**
 * Dashboard figures the contract has no endpoint for, computed from real API records.
 * Nothing here is mock data: empty input gives empty output.
 */
import type { ActivityItem, Appointment, Conversation, Lead, TrendPoint } from '../api/types';

const valid = (iso: string | null): iso is string => !!iso && !Number.isNaN(new Date(iso).getTime());

/** New leads per UTC day, oldest first, from each lead's `created_at`. */
export function leadTrend(leads: Lead[]): TrendPoint[] {
  const perDay = new Map<string, number>();
  for (const l of leads) {
    if (!valid(l.createdAt)) continue;
    const day = new Date(l.createdAt).toISOString().slice(0, 10);
    perDay.set(day, (perDay.get(day) ?? 0) + 1);
  }
  return [...perDay.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([day, value]) => ({
      label: new Date(`${day}T00:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }),
      value,
    }));
}

/** Newest-first feed built from lead, conversation and appointment timestamps. */
export function recentActivity(leads: Lead[], conversations: Conversation[], appointments: Appointment[], limit = 8): ActivityItem[] {
  const items: ActivityItem[] = [];
  for (const l of leads) {
    if (valid(l.createdAt)) items.push({ id: `lead-${l.id}`, text: `New ${l.category} lead: ${l.name ?? 'Anonymous visitor'}`, timestamp: l.createdAt, href: `/leads/${l.id}` });
  }
  for (const c of conversations) {
    const at = c.updatedAt ?? c.createdAt;
    if (valid(at)) items.push({ id: `conv-${c.id}`, text: `Conversation ${c.status}: ${c.title ?? c.id.slice(0, 8)}`, timestamp: at, href: `/conversations/${c.id}` });
  }
  for (const a of appointments) {
    if (valid(a.createdAt)) items.push({ id: `appt-${a.id}`, text: `Viewing booked${a.visitorName ? ` by ${a.visitorName}` : ''}${a.propertyTitle ? ` · ${a.propertyTitle}` : ''}`, timestamp: a.createdAt, href: '/appointments' });
  }
  return items.sort((x, y) => new Date(y.timestamp!).getTime() - new Date(x.timestamp!).getTime()).slice(0, limit);
}

/** Only the keys of `next` whose value differs from `prev` (PATCH bodies stay minimal). */
export function changed<T extends object>(prev: T, next: T): Partial<T> {
  const out: Partial<T> = {};
  for (const k of Object.keys(next) as (keyof T)[]) {
    if (JSON.stringify(prev[k]) !== JSON.stringify(next[k])) out[k] = next[k];
  }
  return out;
}
