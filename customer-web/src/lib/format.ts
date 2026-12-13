import { AGENCY_TIMEZONE } from '../api/config';
import type { ListingType, PropertyStatus } from '../api/types';

export const formatPrice = (n: number, listing: ListingType = 'sale'): string => {
  const base = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(n);
  return listing === 'rent' ? `${base}/mo` : base;
};

/** Backend `property_type` enum values -> labels (also drives the listing filter). */
export const PROPERTY_TYPES: Array<{ value: string; label: string }> = [
  { value: 'condo', label: 'Condo' },
  { value: 'penthouse', label: 'Penthouse' },
  { value: 'villa', label: 'Villa' },
  { value: 'townhouse', label: 'Townhouse' },
  { value: 'single_family', label: 'Single family' },
  { value: 'apartment', label: 'Apartment' },
  { value: 'commercial', label: 'Commercial' },
];

const humanize = (s: string) => s.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());

export const propertyTypeLabel = (v: string): string =>
  PROPERTY_TYPES.find((t) => t.value === v)?.label ?? humanize(v);

const STATUS_LABELS: Record<PropertyStatus, string> = {
  available: 'Available',
  under_offer: 'Under offer',
  sold: 'Sold',
  rented: 'Rented',
  off_market: 'Off market',
};
export const statusLabel = (s: PropertyStatus): string => STATUS_LABELS[s] ?? humanize(s);

/** Appointment status labels (pending | confirmed | completed | cancelled | rescheduled). */
export const appointmentStatusLabel = (s: string): string => humanize(s);

// Slots are shown in the agency timezone returned by the backend, not the browser's.
export const formatSlotDay = (iso: string, tz: string = AGENCY_TIMEZONE): string =>
  new Date(iso).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: tz });

export const formatSlotTime = (iso: string, tz: string = AGENCY_TIMEZONE): string =>
  new Date(iso).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: tz });

export const slotTzName = (iso: string, tz: string = AGENCY_TIMEZONE): string =>
  new Intl.DateTimeFormat('en-US', { timeZone: tz, timeZoneName: 'short' })
    .formatToParts(new Date(iso))
    .find((p) => p.type === 'timeZoneName')?.value ?? '';

export const dayKey = (iso: string, tz: string = AGENCY_TIMEZONE): string =>
  new Intl.DateTimeFormat('en-CA', { timeZone: tz }).format(new Date(iso)); // YYYY-MM-DD

export const cx = (...parts: Array<string | false | null | undefined>): string =>
  parts.filter(Boolean).join(' ');
