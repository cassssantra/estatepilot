// scripts/contract-check.ts
import assert from "node:assert/strict";

// src/api/config.ts
var API_BASE_URL = "{}".VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
var DEMO_FALLBACK_ENABLED = String("{}".VITE_ENABLE_DEMO_FALLBACK ?? "false") === "true";
var AGENCY_TIMEZONE = "{}".VITE_AGENCY_TIMEZONE ?? "America/New_York";
var ASSET_BASE_URL = (() => {
  const explicit = "{}".VITE_ASSET_BASE_URL;
  if (explicit) return explicit.replace(/\/$/, "");
  try {
    return new URL(API_BASE_URL, "{location:{href:http://localhost:5173/}}".location.href).origin;
  } catch {
    return "";
  }
})();

// src/lib/assets.ts
function resolveImageUrl(url) {
  if (!url) return url;
  if (/^(https?:)?\/\//i.test(url) || url.startsWith("data:")) return url;
  if (url.startsWith("/")) return `${ASSET_BASE_URL}${url}`;
  return url;
}

// src/api/adapters.ts
var isObj = (v) => typeof v === "object" && v !== null && !Array.isArray(v);
var str = (v, d = "") => typeof v === "string" ? v : v == null ? d : String(v);
var numOrNull = (v) => {
  if (v == null || v === "") return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
};
var strArray = (v) => Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
var STATUSES = ["available", "under_offer", "sold", "rented", "off_market"];
function toStatus(v) {
  const s = str(v).toLowerCase();
  return STATUSES.includes(s) ? s : "available";
}
function toProperty(raw) {
  const r = isObj(raw) ? raw : {};
  const listing = str(r.listing_type) === "rent" ? "rent" : "sale";
  return {
    id: str(r.id),
    title: str(r.title, "Untitled property"),
    // `description` is absent from chat recommendation summaries.
    description: str(r.description),
    price: Number(r.price ?? 0),
    propertyType: str(r.property_type, "property"),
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
    createdAt: r.created_at ? str(r.created_at) : void 0,
    updatedAt: r.updated_at ? str(r.updated_at) : void 0
  };
}
function toPage(raw, map) {
  const r = isObj(raw) ? raw : {};
  const list = Array.isArray(r.items) ? r.items : [];
  const total = Number(r.total ?? list.length);
  const pageSize = Number(r.page_size ?? (list.length || 12));
  return {
    items: list.map(map),
    total,
    page: Number(r.page ?? 1),
    pageSize,
    totalPages: Number(r.total_pages ?? Math.max(1, Math.ceil(total / Math.max(1, pageSize))))
  };
}
function toSlot(raw, timezone) {
  const r = isObj(raw) ? raw : {};
  return {
    start: str(r.scheduled_start),
    end: str(r.scheduled_end),
    displayLabel: r.display_label ? str(r.display_label) : void 0,
    timezone: timezone ?? AGENCY_TIMEZONE
  };
}
var slotIsBookable = (raw) => !isObj(raw) || raw.available !== false;
function toSlotList(raw, timezone) {
  if (!Array.isArray(raw)) return [];
  return raw.filter(slotIsBookable).map((s) => toSlot(s, timezone)).filter((s) => s.start && s.end);
}
function toSlotsResult(raw) {
  const r = isObj(raw) ? raw : {};
  const timezone = str(r.timezone, AGENCY_TIMEZONE);
  return { timezone, slots: toSlotList(r.slots, timezone) };
}
var CATEGORIES = ["Hot", "Warm", "Cold"];
function toLead(raw) {
  if (!isObj(raw)) return null;
  const cat = str(raw.category);
  return {
    leadId: str(raw.lead_id),
    score: Number(raw.score ?? 0),
    category: CATEGORIES.includes(cat) ? cat : "Cold",
    intent: raw.intent ? str(raw.intent) : void 0,
    followUpConsent: typeof raw.follow_up_consent === "boolean" ? raw.follow_up_consent : void 0
  };
}
function toAppointment(raw) {
  if (!isObj(raw) || !raw.id) return null;
  return {
    id: str(raw.id),
    propertyId: raw.property_id ? str(raw.property_id) : null,
    leadId: raw.lead_id ? str(raw.lead_id) : null,
    start: str(raw.scheduled_start),
    end: str(raw.scheduled_end),
    status: str(raw.status, "pending")
  };
}
function toChatReply(raw) {
  const r = isObj(raw) ? raw : {};
  const recs = Array.isArray(r.recommendations) ? r.recommendations : [];
  return {
    conversationId: str(r.conversation_id),
    assistantMessage: str(r.assistant_message),
    recommendations: recs.map(toProperty),
    slots: toSlotList(r.available_slots),
    lead: toLead(r.lead),
    appointment: toAppointment(r.appointment)
  };
}

// src/lib/format.ts
var formatPrice = (n, listing = "sale") => {
  const base = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
  return listing === "rent" ? `${base}/mo` : base;
};
var formatSlotDay = (iso, tz = AGENCY_TIMEZONE) => new Date(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: tz });
var formatSlotTime = (iso, tz = AGENCY_TIMEZONE) => new Date(iso).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", timeZone: tz });
var slotTzName = (iso, tz = AGENCY_TIMEZONE) => new Intl.DateTimeFormat("en-US", { timeZone: tz, timeZoneName: "short" }).formatToParts(new Date(iso)).find((p) => p.type === "timeZoneName")?.value ?? "";

// scripts/contract-check.ts
var prop = {
  id: "p1",
  title: "Brickell Bayfront Glass Residence (Demo)",
  price: 845e3,
  property_type: "condo",
  listing_type: "sale",
  bedrooms: 2,
  bathrooms: 2,
  area_sqft: 1340,
  city: "Miami",
  locality: "Brickell",
  address: "1450 Demo Brickell Bay Dr",
  image_urls: ["/assets/demo/brickell-condo-1.jpg"],
  status: "available",
  is_demo: true
};
var page = toPage({ items: [prop], total: 12, page: 1, page_size: 10, total_pages: 2 }, toProperty);
assert.equal(page.totalPages, 2);
assert.equal(page.pageSize, 10);
assert.equal(page.items[0].areaSqft, 1340);
assert.equal(page.items[0].images[0], "http://localhost:8000/assets/demo/brickell-condo-1.jpg");
var slots = toSlotsResult({
  timezone: "America/New_York",
  property_id: null,
  slots: [
    { scheduled_start: "2026-12-12T14:00:00Z", scheduled_end: "2026-12-12T15:00:00Z", display_label: "x", available: true },
    { scheduled_start: "2026-12-12T15:00:00Z", scheduled_end: "2026-12-12T16:00:00Z", display_label: "y", available: false }
  ]
});
assert.equal(slots.slots.length, 1);
assert.equal(formatSlotTime(slots.slots[0].start, slots.timezone), "9:00 AM");
assert.equal(formatSlotDay(slots.slots[0].start, slots.timezone), "Sat, Dec 12");
assert.equal(slotTzName(slots.slots[0].start, slots.timezone), "EST");
var chat = toChatReply({
  conversation_id: "c1",
  assistant_message: "hi",
  recommendations: [prop],
  lead: { lead_id: "l1", score: 55, category: "Warm", intent: "buy", follow_up_consent: false },
  appointment: null,
  available_slots: []
});
assert.equal(chat.lead?.leadId, "l1");
assert.equal(chat.appointment, null);
assert.equal(chat.recommendations.length, 1);
var appt = toAppointment({ id: "a1", property_id: "p1", lead_id: null, scheduled_start: "2026-12-12T14:00:00Z", scheduled_end: "2026-12-12T15:00:00Z", status: "pending" });
assert.equal(appt?.status, "pending");
assert.equal(formatPrice(2500, "rent"), "$2,500/mo");
console.log("contract check: OK");
