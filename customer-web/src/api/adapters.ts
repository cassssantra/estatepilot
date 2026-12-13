/**
 * ADAPTERS — backend payload (CONTRACT_HANDOFF.md) -> UI types.
 * Strict to the published contract: snake_case fields, `PaginatedResponse` envelope,
 * `scheduled_start` / `scheduled_end` slot fields, `image_urls`. No alias guessing.
 * Unknown/missing optional fields degrade to safe defaults instead of throwing.
 */
import { resolveImageUrl } from '../lib/assets';
import type {
  AppointmentSummary,
  ChatReply,
  LeadSummary,
  ListingType,
  Page,
  Property,
  PropertyStatus,
  Slot,
  SlotsResult,
} from './types';
import { AGENCY_TIMEZONE } from './config';

type Raw = Record<string, unknown>;

const isObj = (v: unknown): v is Raw => typeof v === 'object' && v !== null && !Array.isArray(v);
const str = (v: unknown, d = ''): string => (typeof v === 'string' ? v : v == null ? d : String(v));
const numOrNull = (v: unknown): number | null => {
  if (v == null || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
};
const strArray = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : []);

const STATUSES: PropertyStatus[] = ['available', 'under_offer', 'sold', 'rented', 'off_market'];

function toStatus(v: unknown): PropertyStatus {
  const s = str(v).toLowerCase() as PropertyStatus;
  return STATUSES.includes(s) ? s : 'available';
}

export function toProperty(raw: unknown): Property {
  const r = isObj(raw) ? raw : {};
  const listing: ListingType = str(r.listing_type) === 'rent' ? 'rent' : 'sale';
  return {
    id: str(r.id),
    title: str(r.title, 'Untitled property'),
    // `description` is absent from chat recommendation summaries.
    description: str(r.description),
    price: Number(r.price ?? 0),
    propertyType: str(r.property_type, 'property'),
    listingType: listing,
    bedrooms: numOrNull(r.bedrooms),
    bathrooms: numOrNull(r.bathrooms),
    areaSqft: numOrNull(r.area_sqft),
    city: str(r.city),
    locality: str(r.locality),
    address: str(r.address),
    images: strArray(r.image_urls).map(resolveImageUrl),
    amenities: strArray(r.amenities),
    status: toStatus(r.status),
    isFeatured: r.is_featured === true,
    isDemo: r.is_demo !== false,
    demoDisclaimer: str(r.demo_disclaimer),
    createdAt: r.created_at ? str(r.created_at) : undefined,
    updatedAt: r.updated_at ? str(r.updated_at) : undefined,
  };
}

/** Backend `PaginatedResponse[T]`: { items, total, page, page_size, total_pages }. */
export function toPage<T>(raw: unknown, map: (x: unknown) => T): Page<T> {
  const r = isObj(raw) ? raw : {};
  const list = Array.isArray(r.items) ? r.items : [];
  const total = Number(r.total ?? list.length);
  const pageSize = Number(r.page_size ?? (list.length || 12));
  return {
    items: list.map(map),
    total,
    page: Number(r.page ?? 1),
    pageSize,
    totalPages: Number(r.total_pages ?? Math.max(1, Math.ceil(total / Math.max(1, pageSize)))),
  };
}

export function toSlot(raw: unknown, timezone?: string): Slot {
  const r = isObj(raw) ? raw : {};
  return {
    start: str(r.scheduled_start),
    end: str(r.scheduled_end),
    displayLabel: r.display_label ? str(r.display_label) : undefined,
    timezone: timezone ?? AGENCY_TIMEZONE,
  };
}

const slotIsBookable = (raw: unknown): boolean => !isObj(raw) || raw.available !== false;

function toSlotList(raw: unknown, timezone?: string): Slot[] {
  if (!Array.isArray(raw)) return [];
  return raw
    .filter(slotIsBookable)
    .map((s) => toSlot(s, timezone))
    .filter((s) => s.start && s.end);
}

/** `GET /appointments/available-slots` -> { timezone, property_id, slots[] }. */
export function toSlotsResult(raw: unknown): SlotsResult {
  const r = isObj(raw) ? raw : {};
  const timezone = str(r.timezone, AGENCY_TIMEZONE);
  return { timezone, slots: toSlotList(r.slots, timezone) };
}

const CATEGORIES = ['Hot', 'Warm', 'Cold'] as const;

function toLead(raw: unknown): LeadSummary | null {
  if (!isObj(raw)) return null;
  const cat = str(raw.category) as (typeof CATEGORIES)[number];
  return {
    leadId: str(raw.lead_id),
    score: Number(raw.score ?? 0),
    category: CATEGORIES.includes(cat) ? cat : 'Cold',
    intent: raw.intent ? str(raw.intent) : undefined,
    followUpConsent: typeof raw.follow_up_consent === 'boolean' ? raw.follow_up_consent : undefined,
  };
}

/** `AppointmentResponse` (create, and the `appointment` field of the chat reply). */
export function toAppointment(raw: unknown): AppointmentSummary | null {
  if (!isObj(raw) || !raw.id) return null;
  return {
    id: str(raw.id),
    propertyId: raw.property_id ? str(raw.property_id) : null,
    leadId: raw.lead_id ? str(raw.lead_id) : null,
    start: str(raw.scheduled_start),
    end: str(raw.scheduled_end),
    status: str(raw.status, 'pending'),
  };
}

export function toChatReply(raw: unknown): ChatReply {
  const r = isObj(raw) ? raw : {};
  const recs = Array.isArray(r.recommendations) ? r.recommendations : [];
  return {
    conversationId: str(r.conversation_id),
    assistantMessage: str(r.assistant_message),
    recommendations: recs.map(toProperty),
    slots: toSlotList(r.available_slots),
    lead: toLead(r.lead),
    appointment: toAppointment(r.appointment),
  };
}
