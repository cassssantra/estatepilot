/**
 * Wire -> UI adapters. The ONLY module that knows backend field names.
 *
 * Field names follow CONTRACT_HANDOFF.md exactly. Three response models are named in the
 * contract without a field list (LeadStatsResponse, LeadDetailResponse,
 * ConversationSummaryResponse); for those the adapters accept the obvious variants and are
 * marked "UNSPECIFIED" below. Nothing is ever invented: a missing field becomes null / [] ("—").
 */
import type {
  Appointment,
  AppointmentPatch,
  Conversation,
  Count,
  DashboardOverview,
  Lead,
  LeadCategory,
  LeadDetail,
  LeadIntent,
  LeadPatch,
  LeadStats,
  Message,
  Page,
  Property,
  PropertyInput,
  Slot,
  SlotList,
} from './types';

type Raw = Record<string, unknown>;

export const isObj = (v: unknown): v is Raw => typeof v === 'object' && v !== null && !Array.isArray(v);

export function str(v: unknown): string | null {
  if (v === null || v === undefined) return null;
  const s = String(v).trim();
  return s === '' ? null : s;
}

export function num(v: unknown): number | null {
  if (v === null || v === undefined || v === '') return null;
  const n = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(n) ? n : null;
}

function strList(v: unknown): string[] {
  if (Array.isArray(v)) return v.map(str).filter((x): x is string => x !== null);
  const one = str(v);
  return one ? [one] : [];
}

/** First defined value among candidate keys. */
function pick(o: Raw, ...keys: string[]): unknown {
  for (const k of keys) if (o[k] !== undefined) return o[k];
  return undefined;
}

function list<T>(v: unknown, map: (r: Raw, i: number) => T): T[] {
  return Array.isArray(v) ? v.filter(isObj).map(map) : [];
}

export function normalizeCategory(v: unknown): LeadCategory {
  const s = String(v ?? '').toLowerCase();
  if (s === 'hot') return 'Hot';
  if (s === 'warm') return 'Warm';
  return 'Cold';
}

export function normalizeIntent(v: unknown): LeadIntent {
  const s = String(v ?? '').toLowerCase();
  return s === 'buy' || s === 'rent' || s === 'sell' ? s : 'unknown';
}

/** Contract pagination envelope: { items, total, page, page_size, total_pages }. */
export function toPage<T>(raw: unknown, map: (r: Raw) => T, req: { page?: number; pageSize?: number } = {}): Page<T> {
  let rows: unknown[] = [];
  let total: number | null = null;
  let page = req.page ?? 1;
  let pageSize = req.pageSize ?? 20;
  let totalPages: number | null = null;
  if (Array.isArray(raw)) {
    rows = raw; // not in the contract; tolerated so a bare list never renders as "empty"
  } else if (isObj(raw)) {
    rows = Array.isArray(raw.items) ? raw.items : [];
    total = num(raw.total);
    page = num(raw.page) ?? page;
    pageSize = num(raw.page_size) ?? pageSize;
    totalPages = num(raw.total_pages);
  }
  const items = rows.filter(isObj).map(map);
  const t = total ?? items.length;
  return { items, total: t, page, pageSize, totalPages: totalPages ?? Math.max(1, Math.ceil(t / Math.max(1, pageSize))) };
}

function toScoreBreakdown(v: unknown): Record<string, number> {
  const out: Record<string, number> = {};
  if (!isObj(v)) return out;
  for (const [k, val] of Object.entries(v)) {
    const n = num(val);
    if (n !== null) out[k] = n;
  }
  return out;
}

export function toLead(r: Raw): Lead {
  return {
    id: String(pick(r, 'id', 'lead_id') ?? ''), // chat/summary payloads use lead_id
    name: str(r.name),
    email: str(r.email),
    phone: str(r.phone),
    intent: normalizeIntent(r.intent),
    budgetMin: num(r.budget_min),
    budgetMax: num(r.budget_max),
    preferredLocation: str(r.preferred_location),
    propertyType: str(r.property_type),
    bedrooms: num(r.bedrooms),
    timeline: str(r.timeline),
    requirements: strList(r.requirements),
    notes: str(r.notes),
    score: num(r.score) ?? 0,
    scoreBreakdown: toScoreBreakdown(r.score_breakdown),
    category: normalizeCategory(r.category),
    // Strictly boolean true only. Never inferred from contact details.
    followUpConsent: r.follow_up_consent === true,
    status: str(r.status) ?? 'new',
    source: str(r.source),
    isDemo: r.is_demo === true,
    createdAt: str(r.created_at),
    updatedAt: str(r.updated_at),
  };
}

export function toMessage(r: Raw, i: number): Message {
  return {
    id: String(r.id ?? i),
    role: String(r.role ?? 'system'),
    content: String(r.content ?? ''),
    recommendedPropertyIds: strList(r.recommended_property_ids),
    timestamp: str(pick(r, 'timestamp', 'created_at')),
  };
}

function flattenExtracted(v: unknown): Record<string, string> {
  const out: Record<string, string> = {};
  if (!isObj(v)) return out;
  for (const [k, val] of Object.entries(v)) {
    if (val === null || val === undefined || val === '') continue;
    if (Array.isArray(val)) {
      if (val.length) out[k.replace(/_/g, ' ')] = val.map((x) => (isObj(x) ? JSON.stringify(x) : String(x))).join(', ');
    } else {
      out[k.replace(/_/g, ' ')] = isObj(val) ? JSON.stringify(val) : String(val);
    }
  }
  return out;
}

/**
 * Handles ConversationSummaryResponse (list) and ConversationDetailResponse (messages + lead).
 * UNSPECIFIED: summary fields beyond the `conversations` table columns (`message_count`, `lead_name`).
 */
export function toConversation(r: Raw): Conversation {
  const hasMessages = Array.isArray(r.messages);
  const msgs = list(r.messages, toMessage);
  const lead = isObj(r.lead) ? r.lead : null;
  return {
    id: String(pick(r, 'id', 'conversation_id') ?? ''),
    leadId: str(r.lead_id) ?? (lead ? str(pick(lead, 'id', 'lead_id')) : null),
    leadName: lead ? str(lead.name) : str(r.lead_name),
    title: str(r.title),
    channel: str(r.channel),
    status: str(r.status) ?? 'unknown',
    messages: msgs,
    messageCount: num(r.message_count) ?? (hasMessages ? msgs.length : null),
    extracted: flattenExtracted(r.extracted_fields),
    createdAt: str(r.created_at),
    updatedAt: str(r.updated_at),
  };
}

export function toProperty(r: Raw): Property {
  return {
    id: String(r.id ?? ''),
    title: String(r.title ?? 'Untitled'),
    description: str(r.description),
    price: num(r.price),
    propertyType: str(r.property_type),
    listingType: str(r.listing_type),
    bedrooms: num(r.bedrooms),
    bathrooms: num(r.bathrooms),
    areaSqft: num(r.area_sqft),
    city: str(r.city),
    locality: str(r.locality),
    address: str(r.address),
    amenities: strList(r.amenities),
    imageUrls: strList(r.image_urls),
    status: str(r.status) ?? 'unknown',
    isFeatured: r.is_featured === true,
    isDemo: r.is_demo === true,
    demoDisclaimer: str(r.demo_disclaimer),
    createdAt: str(r.created_at),
    updatedAt: str(r.updated_at),
  };
}

export function toAppointment(r: Raw): Appointment {
  // AppointmentResponse carries property_id only; an embedded property is used if ever present.
  const prop = isObj(r.property) ? r.property : null;
  return {
    id: String(r.id ?? ''),
    leadId: str(r.lead_id),
    conversationId: str(r.conversation_id),
    propertyId: str(r.property_id),
    propertyTitle: prop ? str(prop.title) : str(r.property_title),
    start: str(r.scheduled_start),
    end: str(r.scheduled_end),
    visitorName: str(r.visitor_name),
    visitorEmail: str(r.visitor_email),
    visitorPhone: str(r.visitor_phone),
    notes: str(r.notes),
    status: str(r.status) ?? 'unknown',
    createdAt: str(r.created_at),
    updatedAt: str(r.updated_at),
  };
}

export function toSlots(raw: unknown): SlotList {
  const o: Raw = isObj(raw) ? raw : {};
  const slots: Slot[] = [];
  for (const s of list(o.slots, (x) => x)) {
    const start = str(s.scheduled_start);
    const end = str(s.scheduled_end);
    if (!start || !end) continue;
    slots.push({ start, end, label: str(s.display_label) ?? start, available: s.available === true });
  }
  return { timezone: str(o.timezone), slots };
}

/** `[{<key>: "x", count: 1}]` (contract) or `{x: 1}` -> Count[]. */
function counts(v: unknown, key: string): Count[] {
  if (Array.isArray(v)) {
    return v.filter(isObj).map((x) => ({ label: String(pick(x, key, 'label') ?? ''), value: num(pick(x, 'count', 'value')) ?? 0 }));
  }
  if (isObj(v)) return Object.entries(v).map(([label, value]) => ({ label, value: num(value) ?? 0 }));
  return [];
}

const countOf = (rows: Count[], label: string): number | null =>
  rows.find((r) => r.label.toLowerCase() === label.toLowerCase())?.value ?? null;

/** GET /crm/dashboard/overview — field names exactly as published. */
export function toOverview(raw: unknown): DashboardOverview {
  const o: Raw = isObj(raw) ? raw : {};
  const byCat = counts(o.leads_by_category, 'category');
  return {
    totalLeads: num(o.total_leads),
    hot: num(o.hot_leads) ?? countOf(byCat, 'Hot'),
    warm: num(o.warm_leads) ?? countOf(byCat, 'Warm'),
    cold: num(o.cold_leads) ?? countOf(byCat, 'Cold'),
    averageLeadScore: num(o.average_lead_score),
    totalProperties: num(o.total_properties),
    availableProperties: num(o.available_properties),
    totalConversations: num(o.total_conversations),
    upcomingAppointmentsCount: num(o.upcoming_appointments),
    leadsByIntent: counts(o.leads_by_intent, 'intent'),
    propertiesByLocality: counts(o.properties_by_locality, 'locality'),
    recentLeads: list(o.recent_leads, toLead),
    upcomingAppointments: list(o.upcoming_appointment_list, toAppointment),
    demoDisclaimer: str(o.demo_disclaimer),
  };
}

/**
 * GET /crm/leads/stats.
 * UNSPECIFIED: the contract lists the concepts ("totals, average score, category breakdown,
 * intent breakdown, status breakdown, consent counts") but no field names, so the likely
 * spellings are accepted. Tighten once LeadStatsResponse is published.
 */
export function toStats(raw: unknown): LeadStats {
  const o: Raw = isObj(raw) ? raw : {};
  const byCat = counts(pick(o, 'leads_by_category', 'category_breakdown', 'by_category', 'categories'), 'category');
  const consent = pick(o, 'consent_counts', 'consent_breakdown', 'follow_up_consent');
  const consented = isObj(consent)
    ? num(pick(consent, 'consented', 'with_consent', 'granted', 'true', 'yes'))
    : num(pick(o, 'consented_leads', 'consented_count', 'follow_up_consent_count', 'with_consent', 'consented'));
  return {
    total: num(pick(o, 'total_leads', 'total')),
    byCategory: {
      Hot: num(o.hot_leads) ?? countOf(byCat, 'Hot'),
      Warm: num(o.warm_leads) ?? countOf(byCat, 'Warm'),
      Cold: num(o.cold_leads) ?? countOf(byCat, 'Cold'),
    },
    byIntent: counts(pick(o, 'leads_by_intent', 'intent_breakdown', 'by_intent', 'intents'), 'intent'),
    byStatus: counts(pick(o, 'leads_by_status', 'status_breakdown', 'by_status', 'statuses'), 'status'),
    averageScore: num(pick(o, 'average_lead_score', 'average_score', 'avg_score')),
    consentedCount: consented,
  };
}

/**
 * GET /crm/leads/{id}.
 * UNSPECIFIED: whether lead fields are flat or nested under `lead`; both are read.
 */
export function toLeadDetail(raw: unknown): LeadDetail {
  const o: Raw = isObj(raw) ? raw : {};
  return {
    lead: toLead(isObj(o.lead) ? o.lead : o),
    conversations: list(o.conversations, toConversation),
    appointments: list(o.appointments, toAppointment),
  };
}

function toWire(p: object, map: Record<string, string>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(p)) if (map[k] && v !== undefined) out[map[k]] = v;
  return out;
}

/** UI patch -> PATCH /crm/leads/{id} body. Score, breakdown and category can never be sent. */
export function leadPatchToWire(p: LeadPatch | Record<string, unknown>): Record<string, unknown> {
  return toWire(p, {
    name: 'name',
    email: 'email',
    phone: 'phone',
    intent: 'intent',
    budgetMin: 'budget_min',
    budgetMax: 'budget_max',
    preferredLocation: 'preferred_location',
    propertyType: 'property_type',
    bedrooms: 'bedrooms',
    timeline: 'timeline',
    requirements: 'requirements',
    notes: 'notes',
    followUpConsent: 'follow_up_consent',
    status: 'status',
  });
}

/** UI input -> PropertyCreate / PropertyUpdate body. is_demo and demo_disclaimer are left to the backend. */
export function propertyToWire(p: Partial<PropertyInput>): Record<string, unknown> {
  return toWire(p, {
    title: 'title',
    description: 'description',
    price: 'price',
    propertyType: 'property_type',
    listingType: 'listing_type',
    bedrooms: 'bedrooms',
    bathrooms: 'bathrooms',
    areaSqft: 'area_sqft',
    city: 'city',
    locality: 'locality',
    address: 'address',
    amenities: 'amenities',
    imageUrls: 'image_urls',
    status: 'status',
    isFeatured: 'is_featured',
  });
}

/** UI patch -> AppointmentUpdate body. */
export function appointmentPatchToWire(p: AppointmentPatch): Record<string, unknown> {
  return toWire(p, {
    status: 'status',
    start: 'scheduled_start',
    end: 'scheduled_end',
    notes: 'notes',
    propertyId: 'property_id',
    visitorName: 'visitor_name',
    visitorEmail: 'visitor_email',
    visitorPhone: 'visitor_phone',
  });
}
