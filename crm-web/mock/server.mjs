#!/usr/bin/env node
/**
 * DEV-ONLY contract mock for the EstatePilot FastAPI backend (CONTRACT_HANDOFF.md).
 *
 * All mock data in this repository lives in this one file. It is never imported by `src/`
 * and is not part of the production build. Use it to run the CRM without the real backend:
 *
 *   npm run mock          # http://localhost:8000
 *   npm run dev           # CRM proxies /api to VITE_PROXY_TARGET (default http://localhost:8000)
 *
 * State is in memory and resets on restart. Shapes the contract leaves unspecified
 * (LeadStatsResponse, LeadDetailResponse, ConversationSummaryResponse) are this mock's guess.
 */
import { createServer } from 'node:http';
import { randomUUID } from 'node:crypto';

const PORT = Number(process.env.MOCK_PORT || 8000);
const P = '/api/v1';
const HOUR = 3600e3;
const DAY = 24 * HOUR;
const iso = (ms) => new Date(ms).toISOString().replace('.000Z', 'Z');
const now = Date.now();
/** Top of the hour, `d` days from today, at `h`:00 UTC. */
const at = (d, h) => iso(new Date(new Date(now + d * DAY).toISOString().slice(0, 10) + 'T00:00:00Z').getTime() + h * HOUR);
const DISCLAIMER = 'Fictional Skyline Realty demo listing. Not a real property.';

const property = (title, price, type, listing, bd, ba, sqft, locality, status, featured, ageDays) => ({
  id: randomUUID(), title: `${title} (Demo)`, description: `Fictional ${type.replace('_', ' ')} in ${locality}.`, price, property_type: type,
  listing_type: listing, bedrooms: bd, bathrooms: ba, area_sqft: sqft, city: 'Miami', locality,
  address: `${100 + Math.floor(price % 900)} Demo ${locality} Ave, Miami, FL`, amenities: ['pool', 'gym', 'parking'].slice(0, 1 + (bd % 3)),
  image_urls: [], status, is_featured: featured, is_demo: true, demo_disclaimer: DISCLAIMER,
  created_at: iso(now - ageDays * DAY), updated_at: iso(now - ageDays * DAY),
});
const properties = [
  property('Brickell Bayfront Glass Residence', 845000, 'condo', 'sale', 2, 2, 1340, 'Brickell', 'available', true, 30),
  property('Brickell Skyline Penthouse', 2950000, 'penthouse', 'sale', 4, 4.5, 3900, 'Brickell', 'under_offer', true, 28),
  property('Brickell Key Rental', 5200, 'apartment', 'rent', 2, 2, 1100, 'Brickell', 'available', false, 21),
  property('Coral Gables Garden Villa', 1890000, 'villa', 'sale', 5, 4, 4200, 'Coral Gables', 'available', true, 20),
  property('Coconut Grove Townhouse', 1150000, 'townhouse', 'sale', 3, 2.5, 2100, 'Coconut Grove', 'available', false, 18),
  property('Wynwood Loft Apartment', 3400, 'apartment', 'rent', 1, 1, 780, 'Wynwood', 'rented', false, 15),
  property('Edgewater Bay Condo', 690000, 'condo', 'sale', 2, 2, 1180, 'Edgewater', 'available', false, 12),
  property('Pinecrest Family Home', 1425000, 'single_family', 'sale', 4, 3, 3100, 'Pinecrest', 'sold', false, 40),
  property('Downtown Retail Unit', 980000, 'commercial', 'sale', 0, 1, 1600, 'Downtown', 'available', false, 9),
  property('South Beach Ocean Condo', 1275000, 'condo', 'sale', 3, 3, 1750, 'South Beach', 'off_market', false, 6),
];

const WEIGHTS = { intent: 20, budget: 20, timeline: 20, requirements: 15, contact_consent: 15, engagement: 10 };
function rescore(l) {
  const b = {
    intent: l.intent === 'unknown' ? 0 : WEIGHTS.intent,
    budget: l.budget_max || l.budget_min ? WEIGHTS.budget : 0,
    timeline: { immediate: 20, '1_3_months': 15, '3_6_months': 10, '6_plus_months': 5, exploring: 2 }[l.timeline] ?? 0,
    requirements: Math.min(WEIGHTS.requirements, l.requirements.length * 5),
    contact_consent: l.follow_up_consent ? WEIGHTS.contact_consent : 0,
    engagement: l.score_breakdown?.engagement ?? 5,
  };
  l.score_breakdown = b;
  l.score = Object.values(b).reduce((a, x) => a + x, 0);
  l.category = l.score >= 70 ? 'Hot' : l.score >= 40 ? 'Warm' : 'Cold';
  return l;
}
const lead = (name, email, phone, intent, min, max, loc, type, bd, timeline, reqs, consent, status, source, ageDays) =>
  rescore({
    id: randomUUID(), name, email, phone, intent, budget_min: min, budget_max: max, preferred_location: loc, property_type: type,
    bedrooms: bd, timeline, requirements: reqs, notes: null, score: 0, score_breakdown: { engagement: 5 + (ageDays % 6) }, category: 'Cold',
    follow_up_consent: consent, status, source, is_demo: true, created_at: iso(now - ageDays * DAY - 3 * HOUR), updated_at: iso(now - ageDays * DAY),
  });
const leads = [
  lead('Jordan Rivera', 'jordan@example.com', '+1-305-555-0199', 'buy', 700000, 900000, 'Brickell', 'condo', 2, 'immediate', ['bay view', 'parking'], true, 'viewing_scheduled', 'ai_chat', 0),
  lead('Priya Natarajan', 'priya@example.com', null, 'buy', 1500000, 2000000, 'Coral Gables', 'villa', 4, '1_3_months', ['garden', 'pool', 'home office'], true, 'qualified', 'ai_chat', 1),
  lead('Marcus Lee', 'marcus@example.com', '+1-305-555-0142', 'rent', null, 5500, 'Brickell', 'apartment', 2, 'immediate', ['pet friendly'], true, 'contacted', 'website_form', 1),
  lead('Elena Petrova', 'elena@example.com', null, 'buy', null, 1200000, 'Coconut Grove', 'townhouse', 3, '3_6_months', ['walkable'], false, 'new', 'ai_chat', 2),
  lead('Sam Okafor', null, '+1-305-555-0177', 'sell', null, null, 'Pinecrest', 'single_family', null, '3_6_months', [], true, 'contacted', 'crm_manual', 3),
  lead('Dana Whitfield', 'dana@example.com', '+1-305-555-0110', 'rent', 3000, 3600, 'Wynwood', 'apartment', 1, '6_plus_months', [], false, 'new', 'demo_seed', 4),
  lead(null, null, null, 'unknown', null, null, null, null, null, 'exploring', [], false, 'new', 'ai_chat', 4),
  lead('Tom Alvarez', 'tom@example.com', null, 'buy', null, 700000, 'Edgewater', 'condo', 2, 'exploring', [], false, 'closed_lost', 'demo_seed', 6),
];

const conversation = (lead, title, status, fields, ageH, turns) => {
  const id = randomUUID();
  const start = now - ageH * HOUR;
  return {
    id, lead_id: lead?.id ?? null, title, channel: 'web_chat', status, extracted_fields: fields, is_demo: true,
    created_at: iso(start), updated_at: iso(start + turns.length * 40e3),
    messages: turns.map(([role, content, recs], i) => ({
      id: randomUUID(), conversation_id: id, role, content, recommended_property_ids: recs ?? [], timestamp: iso(start + i * 40e3),
    })),
  };
};
const conversations = [
  conversation(leads[0], 'Brickell 2-bed condo search', 'active', { intent: 'buy', budget_max: 900000, bedrooms: 2, preferred_location: 'Brickell', requirements: ['bay view', 'parking'] }, 5, [
    ['user', "I'm looking for a 2-bedroom condo in Miami under $900,000"],
    ['assistant', 'I found 2 demo listings in Miami matching a 2-bedroom condo under $900,000.', [properties[0].id, properties[6].id]],
    ['user', 'The Brickell one looks great. Can I see it this week?'],
    ['assistant', 'Of course. I have booked a viewing and sent you the details.'],
  ]),
  conversation(leads[1], 'Coral Gables villa enquiry', 'completed', { intent: 'buy', property_type: 'villa', bedrooms: 4, timeline: '1_3_months' }, 26, [
    ['user', 'Do you have villas with a garden in Coral Gables?'],
    ['assistant', 'Yes, here is a demo villa with a garden and pool.', [properties[3].id]],
  ]),
  conversation(leads[2], 'Brickell rental', 'completed', { intent: 'rent', budget_max: 5500, requirements: ['pet friendly'] }, 30, [
    ['user', 'Any pet friendly rentals in Brickell under $5,500?'],
    ['assistant', 'This demo rental may fit.', [properties[2].id]],
  ]),
  conversation(leads[3], 'Coconut Grove townhouse', 'active', { intent: 'buy', budget_max: 1200000 }, 50, [
    ['user', 'Looking for a townhouse around 1.2M'],
    ['assistant', 'Here is a demo townhouse in Coconut Grove.', [properties[4].id]],
  ]),
  conversation(leads[6], null, 'archived', {}, 100, [['user', 'hello'], ['assistant', 'Hi! How can I help you find a home today?']]),
];

const appointment = (lead, conv, prop, d, h, status, notes) => ({
  id: randomUUID(), lead_id: lead?.id ?? null, conversation_id: conv?.id ?? null, property_id: prop?.id ?? null,
  scheduled_start: at(d, h), scheduled_end: at(d, h + 1), visitor_name: lead?.name ?? null, visitor_email: lead?.email ?? null,
  visitor_phone: lead?.phone ?? null, notes, status, is_demo: true, created_at: iso(now - 4 * HOUR), updated_at: iso(now - 4 * HOUR),
});
const appointments = [
  appointment(leads[0], conversations[0], properties[0], 1, 15, 'confirmed', 'Interested in bay view units'),
  appointment(leads[1], conversations[1], properties[3], 2, 16, 'pending', null),
  appointment(leads[2], conversations[2], properties[2], 3, 14, 'pending', 'Bringing a dog'),
  appointment(leads[3], conversations[3], properties[4], -2, 15, 'completed', null),
  appointment(leads[5], null, properties[5], -5, 17, 'cancelled', 'Visitor cancelled'),
];

/* ---------- helpers ---------- */
class ApiError extends Error {
  constructor(status, code, message, details = null) {
    super(message);
    Object.assign(this, { status, code, details });
  }
}
const notFound = (what) => new ApiError(404, 'NOT_FOUND', `${what} not found.`);
const find = (rows, id, what) => rows.find((r) => r.id === id) ?? (() => { throw notFound(what); })();
const tally = (rows, key) => Object.entries(rows.reduce((m, r) => ({ ...m, [r[key]]: (m[r[key]] ?? 0) + 1 }), {})).map(([k, count]) => ({ [key]: k, count }));
const has = (row, q) => !q || JSON.stringify(Object.values(row)).toLowerCase().includes(q.toLowerCase());

function paginate(rows, q, defaultSize, sortable, defaultSort) {
  const page = Math.max(1, Number(q.get('page') ?? 1));
  const size = Number(q.get('page_size') ?? defaultSize);
  if (!(size >= 1 && size <= 100)) throw new ApiError(422, 'VALIDATION_ERROR', 'Request validation failed.', [{ loc: ['query', 'page_size'], msg: 'Input should be between 1 and 100' }]);
  const by = q.get('sort_by') ?? defaultSort;
  if (!sortable.includes(by)) throw new ApiError(422, 'VALIDATION_ERROR', 'Request validation failed.', [{ loc: ['query', 'sort_by'], msg: `Input should be one of: ${sortable.join(', ')}` }]);
  const dir = (q.get('sort_order') ?? 'desc') === 'asc' ? 1 : -1;
  const sorted = [...rows].sort((a, b) => ((a[by] ?? -Infinity) > (b[by] ?? -Infinity) ? 1 : (a[by] ?? -Infinity) < (b[by] ?? -Infinity) ? -1 : 0) * dir);
  return { items: sorted.slice((page - 1) * size, page * size), total: rows.length, page, page_size: size, total_pages: Math.max(1, Math.ceil(rows.length / size)) };
}
const summary = (c) => { const { messages, ...rest } = c; return { ...rest, message_count: messages.length }; };
const leadSummary = (l) => l && { lead_id: l.id, name: l.name, score: l.score, category: l.category, intent: l.intent, follow_up_consent: l.follow_up_consent };
const ACTIVE = ['pending', 'confirmed', 'rescheduled'];
const overlaps = (a, start, end) => a.scheduled_start < end && start < a.scheduled_end;
const assign = (row, body, keys) => { for (const k of keys) if (k in body) row[k] = body[k]; row.updated_at = iso(Date.now()); return row; };

function slotsFor(date, propertyId) {
  const out = [];
  // 09:00-18:00 America/New_York (EST = UTC-5), 60-minute slots.
  for (let h = 14; h < 23; h++) {
    const start = iso(new Date(`${date}T00:00:00Z`).getTime() + h * HOUR);
    const end = iso(new Date(start).getTime() + HOUR);
    const taken = appointments.some((a) => ACTIVE.includes(a.status) && (!propertyId || a.property_id === propertyId) && overlaps(a, start, end));
    const local = (t) => new Date(t).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' });
    const d = new Date(start).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'America/New_York' });
    out.push({ scheduled_start: start, scheduled_end: end, display_label: `${d} · ${local(start)} - ${local(end)} EST`, available: !taken && new Date(start).getTime() > Date.now() });
  }
  return out;
}

/* ---------- routes ---------- */
function route(method, path, q, body) {
  const seg = path.split('/').filter(Boolean);
  const [a, b, c] = seg;
  if (method === 'GET' && path === '/health') return { status: 'ok', service: 'EstatePilot AI Backend (contract mock)', database: 'connected', demo_mode: true };

  if (method === 'GET' && path === '/appointments/available-slots') {
    const date = q.get('date') ?? iso(Date.now() + DAY).slice(0, 10);
    return { timezone: 'America/New_York', property_id: q.get('property_id'), slots: slotsFor(date, q.get('property_id')) };
  }

  if (a !== 'crm') throw notFound('Route');

  if (method === 'GET' && path === '/crm/dashboard/overview') {
    const upcoming = appointments.filter((x) => ACTIVE.includes(x.status) && new Date(x.scheduled_start).getTime() > Date.now()).sort((x, y) => (x.scheduled_start > y.scheduled_start ? 1 : -1));
    const n = (cat) => leads.filter((l) => l.category === cat).length;
    return {
      total_leads: leads.length, hot_leads: n('Hot'), warm_leads: n('Warm'), cold_leads: n('Cold'),
      average_lead_score: leads.length ? Math.round((leads.reduce((s, l) => s + l.score, 0) / leads.length) * 10) / 10 : 0,
      total_properties: properties.length, available_properties: properties.filter((p) => p.status === 'available').length,
      total_conversations: conversations.length, upcoming_appointments: upcoming.length,
      leads_by_category: tally(leads, 'category'), leads_by_intent: tally(leads, 'intent'), properties_by_locality: tally(properties, 'locality'),
      recent_leads: [...leads].sort((x, y) => (x.created_at < y.created_at ? 1 : -1)).slice(0, 5), upcoming_appointment_list: upcoming.slice(0, 5),
      demo_disclaimer: 'All metrics reflect fictional Skyline Realty demo records.',
    };
  }

  if (b === 'leads') {
    if (method === 'GET' && !c) {
      const f = (k) => q.get(k);
      const rows = leads.filter((l) =>
        has(l, f('search')) && (!f('category') || l.category === f('category')) && (!f('intent') || l.intent === f('intent')) && (!f('status') || l.status === f('status')) &&
        (f('follow_up_consent') === null || String(l.follow_up_consent) === f('follow_up_consent')) &&
        (!f('min_score') || l.score >= Number(f('min_score'))) && (!f('max_score') || l.score <= Number(f('max_score'))));
      return paginate(rows, q, 20, ['score', 'created_at', 'updated_at', 'budget_max'], 'created_at');
    }
    if (method === 'GET' && c === 'stats') {
      return {
        total_leads: leads.length, average_lead_score: Math.round((leads.reduce((s, l) => s + l.score, 0) / leads.length) * 10) / 10,
        leads_by_category: tally(leads, 'category'), leads_by_intent: tally(leads, 'intent'), leads_by_status: tally(leads, 'status'),
        consent_counts: { consented: leads.filter((l) => l.follow_up_consent).length, not_consented: leads.filter((l) => !l.follow_up_consent).length },
      };
    }
    const l = find(leads, c, 'Lead');
    if (method === 'GET') return { ...l, conversations: conversations.filter((x) => x.lead_id === l.id).map(summary), appointments: appointments.filter((x) => x.lead_id === l.id) };
    if (method === 'PATCH') {
      if (body.budget_min != null && body.budget_max != null && body.budget_min > body.budget_max) throw new ApiError(400, 'INVALID_BUDGET', 'budget_min cannot exceed budget_max.');
      return rescore(assign(l, body, ['name', 'email', 'phone', 'intent', 'budget_min', 'budget_max', 'preferred_location', 'property_type', 'bedrooms', 'timeline', 'requirements', 'notes', 'follow_up_consent', 'status']));
    }
  }

  if (b === 'conversations') {
    if (method === 'GET' && !c) {
      const rows = conversations.filter((x) => has(x, q.get('search')) && (!q.get('status') || x.status === q.get('status')) && (!q.get('lead_id') || x.lead_id === q.get('lead_id')));
      return paginate(rows.map(summary), q, 20, ['created_at', 'updated_at'], 'updated_at');
    }
    const x = find(conversations, c, 'Conversation');
    if (method === 'GET') return { ...x, lead: leadSummary(leads.find((l) => l.id === x.lead_id)) ?? null };
  }

  if (b === 'properties') {
    const KEYS = ['title', 'description', 'price', 'property_type', 'listing_type', 'bedrooms', 'bathrooms', 'area_sqft', 'city', 'locality', 'address', 'amenities', 'image_urls', 'status', 'is_featured'];
    if (method === 'GET' && !c) {
      const f = (k) => q.get(k);
      const rows = properties.filter((p) => has(p, f('search')) && ['city', 'locality', 'property_type', 'listing_type', 'status'].every((k) => !f(k) || p[k] === f(k)) &&
        (!f('min_price') || p.price >= Number(f('min_price'))) && (!f('max_price') || p.price <= Number(f('max_price'))));
      return paginate(rows, q, 12, ['price', 'created_at', 'bedrooms', 'area_sqft'], 'created_at');
    }
    if (method === 'POST' && !c) {
      const missing = ['title', 'price', 'property_type', 'city', 'locality', 'address'].filter((k) => body[k] === undefined || body[k] === null || body[k] === '');
      if (missing.length) throw new ApiError(422, 'VALIDATION_ERROR', 'Request validation failed.', missing.map((k) => ({ loc: ['body', k], msg: 'Field required' })));
      const p = assign({ id: randomUUID(), description: '', listing_type: 'sale', bedrooms: 0, bathrooms: 0, area_sqft: 0, amenities: [], image_urls: [], status: 'available', is_featured: false, is_demo: true, demo_disclaimer: DISCLAIMER, created_at: iso(Date.now()) }, body, KEYS);
      properties.push(p);
      return [201, p];
    }
    const p = find(properties, c, 'Property');
    if (method === 'GET') return p;
    if (method === 'PATCH') return assign(p, body, KEYS);
    if (method === 'DELETE') { properties.splice(properties.indexOf(p), 1); return { deleted: true, id: p.id }; }
  }

  if (b === 'appointments') {
    if (method === 'GET' && !c) {
      const f = (k) => q.get(k);
      const rows = appointments.filter((x) => ['status', 'property_id', 'lead_id'].every((k) => !f(k) || x[k] === f(k)) &&
        (!f('date_from') || x.scheduled_start >= f('date_from')) && (!f('date_to') || x.scheduled_start.slice(0, 10) <= f('date_to').slice(0, 10)));
      return paginate(rows, q, 20, ['scheduled_start', 'created_at', 'updated_at'], 'scheduled_start');
    }
    const x = find(appointments, c, 'Appointment');
    if (method === 'PATCH') {
      const start = body.scheduled_start ?? x.scheduled_start;
      const end = body.scheduled_end ?? x.scheduled_end;
      const status = body.status ?? x.status;
      const moved = start !== x.scheduled_start || end !== x.scheduled_end;
      const reactivated = ACTIVE.includes(status) && !ACTIVE.includes(x.status);
      if (!(start < end)) throw new ApiError(400, 'INVALID_TIME_WINDOW', 'scheduled_end must be after scheduled_start.');
      if (moved && new Date(start).getTime() < Date.now()) throw new ApiError(400, 'SLOT_IN_PAST', 'The requested viewing slot is in the past.');
      if ((moved || reactivated) && appointments.some((o) => o !== x && ACTIVE.includes(o.status) && o.property_id === (body.property_id ?? x.property_id) && overlaps(o, start, end))) {
        throw new ApiError(409, 'APPOINTMENT_CONFLICT', 'The requested viewing slot is no longer available.');
      }
      return assign(x, body, ['status', 'scheduled_start', 'scheduled_end', 'notes', 'property_id', 'visitor_name', 'visitor_email', 'visitor_phone']);
    }
    if (method === 'DELETE') { appointments.splice(appointments.indexOf(x), 1); return { deleted: true, id: x.id }; }
  }
  throw notFound('Route');
}

createServer((req, res) => {
  const url = new URL(req.url, 'http://x');
  const send = (status, data) => {
    res.writeHead(status, { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'GET,POST,PATCH,DELETE,OPTIONS' });
    res.end(JSON.stringify(data));
  };
  if (req.method === 'OPTIONS') return send(204, {});
  let raw = '';
  req.on('data', (d) => (raw += d));
  req.on('end', () => {
    try {
      const path = url.pathname === '/health' ? '/health' : url.pathname.startsWith(P) ? url.pathname.slice(P.length) : null;
      if (path === null) throw notFound('Route');
      // Mock auth: demo credentials admin / admin (dev only). Mirrors the real backend's contract.
      if (path === '/auth/login' && req.method === 'POST') {
        const b = raw ? JSON.parse(raw) : {};
        if (b.username === 'admin' && b.password === 'admin') return send(200, { access_token: 'mock-token', token_type: 'bearer', expires_in: 28800, username: 'admin' });
        return send(401, { error: { code: 'INVALID_CREDENTIALS', message: 'Incorrect username or password.', details: null } });
      }
      if (path !== '/health' && req.headers.authorization !== 'Bearer mock-token') {
        return send(401, { error: { code: 'UNAUTHORIZED', message: 'Authentication required.', details: null } });
      }
      if (path === '/auth/me') return send(200, { username: 'admin', role: 'admin' });
      const out = route(req.method, path, url.searchParams, raw ? JSON.parse(raw) : {});
      Array.isArray(out) && typeof out[0] === 'number' ? send(out[0], out[1]) : send(200, out);
    } catch (e) {
      if (e instanceof ApiError) send(e.status, { error: { code: e.code, message: e.message, details: e.details } });
      else send(500, { error: { code: 'INTERNAL_ERROR', message: 'An unexpected error occurred.', details: null } });
    }
  });
}).listen(PORT, () => console.log(`EstatePilot contract mock on http://localhost:${PORT}${P} (dev only, in-memory)`));
