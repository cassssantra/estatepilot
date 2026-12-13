import { describe, expect, it } from 'vitest';
import { AxiosError, type AxiosResponse } from 'axios';
import {
  appointmentPatchToWire,
  leadPatchToWire,
  normalizeCategory,
  propertyToWire,
  toAppointment,
  toConversation,
  toLead,
  toLeadDetail,
  toOverview,
  toPage,
  toProperty,
  toSlots,
  toStats,
} from '../api/adapters';
import { errorCode, errorMessage } from '../api/client';
import { query } from '../api/endpoints';
import { changed, leadTrend, recentActivity } from '../lib/derive';
import { budget, isUpcoming, money } from '../lib/format';
import { APPOINTMENT, CONVERSATION_DETAIL, LEAD, OVERVIEW, PROPERTY, SLOTS } from './fixtures/contract';

const httpError = (status: number, data: unknown) =>
  new AxiosError('x', 'ERR', undefined, undefined, { status, data } as AxiosResponse);

describe('toLead', () => {
  it('never infers consent from contact details', () => {
    const l = toLead({ id: '1', email: 'a@b.co', phone: '555', follow_up_consent: false, category: 'Hot', score: 90 });
    expect(l.followUpConsent).toBe(false);
    expect(l.category).toBe('Hot');
  });
  it('treats missing consent as false and missing contact as null', () => {
    const l = toLead({ id: '2', category: 'Warm' });
    expect(l.followUpConsent).toBe(false);
    expect(l.email).toBeNull();
    expect(l.name).toBeNull();
  });
  it('reads every contract field', () => {
    const l = toLead(LEAD);
    expect(l).toMatchObject({
      budgetMax: 900000,
      preferredLocation: 'Miami',
      requirements: ['bay view', 'parking'],
      notes: 'Prefers weekends',
      status: 'qualified',
      source: 'ai_chat',
      timeline: '1_3_months',
      isDemo: true,
    });
    expect(l.scoreBreakdown.intent).toBe(20);
  });
});

describe('normalizeCategory', () => {
  it('is case-insensitive and defaults to Cold', () => {
    expect(normalizeCategory('hot')).toBe('Hot');
    expect(normalizeCategory('WARM')).toBe('Warm');
    expect(normalizeCategory(undefined)).toBe('Cold');
  });
});

describe('toPage', () => {
  it('reads the contract pagination envelope', () => {
    const p = toPage({ items: [{ id: 'a' }], total: 12, page: 2, page_size: 10, total_pages: 2 }, toLead);
    expect(p).toMatchObject({ total: 12, page: 2, pageSize: 10, totalPages: 2 });
  });
  it('returns an empty page for garbage', () => {
    expect(toPage(null, toLead).items).toEqual([]);
  });
});

describe('query', () => {
  it('uses the contract parameter names', () => {
    expect(query({ page: 2, pageSize: 15, search: 'mia', sort: 'budget_max', order: 'asc', category: 'Hot', status: '' })).toEqual({
      page: 2,
      page_size: 15,
      search: 'mia',
      sort_by: 'budget_max',
      sort_order: 'asc',
      category: 'Hot',
    });
  });
});

describe('toOverview', () => {
  it('leaves absent metrics null instead of inventing zeros', () => {
    const o = toOverview({});
    expect(o.totalLeads).toBeNull();
    expect(o.hot).toBeNull();
    expect(o.propertiesByLocality).toEqual([]);
  });
  it('reads the published overview response', () => {
    const o = toOverview(OVERVIEW);
    expect([o.totalLeads, o.hot, o.warm, o.cold]).toEqual([8, 3, 3, 2]);
    expect(o.averageLeadScore).toBe(61.5);
    expect([o.totalProperties, o.availableProperties, o.totalConversations, o.upcomingAppointmentsCount]).toEqual([10, 8, 5, 3]);
    expect(o.leadsByIntent).toEqual([{ label: 'buy', value: 6 }, { label: 'rent', value: 2 }]);
    expect(o.propertiesByLocality).toEqual([{ label: 'Brickell', value: 3 }]);
    expect(o.recentLeads[0].id).toBe(LEAD.id);
    expect(o.upcomingAppointments[0].start).toBe(APPOINTMENT.scheduled_start);
    expect(o.demoDisclaimer).toContain('fictional');
  });
});

describe('toStats (field names unspecified in the contract)', () => {
  it('accepts array breakdowns and a consent object', () => {
    const s = toStats({
      total_leads: 8,
      average_score: 61.5,
      category_breakdown: [{ category: 'Hot', count: 3 }],
      status_breakdown: [{ status: 'new', count: 5 }],
      consent_counts: { consented: 4, not_consented: 4 },
    });
    expect(s).toMatchObject({ total: 8, averageScore: 61.5, consentedCount: 4 });
    expect(s.byCategory.Hot).toBe(3);
    expect(s.byStatus).toEqual([{ label: 'new', value: 5 }]);
  });
});

describe('toLeadDetail', () => {
  it('reads flat lead fields with conversations and appointments', () => {
    const d = toLeadDetail({ ...LEAD, conversations: [{ id: 'c1', lead_id: LEAD.id, status: 'active' }], appointments: [APPOINTMENT] });
    expect(d.lead.name).toBe('Jordan Rivera');
    expect(d.conversations[0].messageCount).toBeNull();
    expect(d.appointments).toHaveLength(1);
  });
  it('reads a nested lead object', () => {
    expect(toLeadDetail({ lead: LEAD, conversations: [], appointments: [] }).lead.id).toBe(LEAD.id);
  });
});

describe('toConversation', () => {
  it('reads messages, recommendations and the linked lead', () => {
    const c = toConversation(CONVERSATION_DETAIL);
    expect(c.messages).toHaveLength(2);
    expect(c.messages[1].recommendedPropertyIds).toEqual([PROPERTY.id]);
    expect(c.messages[0].timestamp).toBe('2026-12-09T15:00:00Z');
    expect(c.leadName).toBe('Jordan Rivera');
    expect(c.extracted).toEqual({ intent: 'buy', 'budget max': '900000' });
  });
});

describe('toProperty / propertyToWire', () => {
  it('keeps city and locality separate', () => {
    const p = toProperty(PROPERTY);
    expect([p.city, p.locality, p.listingType, p.isFeatured]).toEqual(['Miami', 'Brickell', 'sale', true]);
    expect(p.amenities).toEqual(['pool', 'gym']);
  });
  it('maps to snake_case and never sends is_demo', () => {
    expect(propertyToWire({ areaSqft: 1340, listingType: 'rent', isFeatured: true, ...({ isDemo: false } as object) })).toEqual({
      area_sqft: 1340,
      listing_type: 'rent',
      is_featured: true,
    });
  });
});

describe('appointments', () => {
  it('reads AppointmentResponse', () => {
    const a = toAppointment(APPOINTMENT);
    expect(a).toMatchObject({ start: '2026-12-12T14:00:00Z', visitorEmail: 'jordan@example.com', status: 'confirmed', propertyTitle: null });
  });
  it('maps a reschedule patch to scheduled_start/end', () => {
    expect(appointmentPatchToWire({ start: 'a', end: 'b', notes: null })).toEqual({ scheduled_start: 'a', scheduled_end: 'b', notes: null });
  });
  it('reads available slots', () => {
    const s = toSlots(SLOTS);
    expect(s.timezone).toBe('America/New_York');
    expect(s.slots.map((x) => x.available)).toEqual([true, false]);
    expect(s.slots[0].label).toContain('9:00 AM');
  });
});

describe('leadPatchToWire', () => {
  it('maps every PATCH field and can never send score or category', () => {
    const w = leadPatchToWire({ budgetMax: 900000, preferredLocation: 'Miami', followUpConsent: true, status: 'contacted', notes: null, score: 100, category: 'Hot' });
    expect(w).toEqual({ budget_max: 900000, preferred_location: 'Miami', follow_up_consent: true, status: 'contacted', notes: null });
  });
});

describe('errorMessage', () => {
  it('reads the contract error envelope', () => {
    const e = httpError(409, { error: { code: 'APPOINTMENT_CONFLICT', message: 'The requested viewing slot is no longer available.', details: null } });
    expect(errorMessage(e)).toBe('The requested viewing slot is no longer available.');
    expect(errorCode(e)).toBe('APPOINTMENT_CONFLICT');
  });
  it('appends validation details', () => {
    const e = httpError(422, { error: { code: 'VALIDATION_ERROR', message: 'Request validation failed.', details: [{ loc: ['body', 'price'], msg: 'Input should be greater than 0' }] } });
    expect(errorMessage(e)).toBe('Request validation failed. (price: Input should be greater than 0)');
  });
  it('falls back safely without an envelope', () => {
    expect(errorMessage(httpError(500, '<html>'))).toBe('The server reported an error. Try again shortly.');
  });
});

describe('derived dashboard data', () => {
  const leads = [
    toLead({ id: 'a', created_at: '2026-12-08T10:00:00Z', category: 'Hot', name: 'A' }),
    toLead({ id: 'b', created_at: '2026-12-09T09:00:00Z' }),
    toLead({ id: 'c', created_at: '2026-12-09T18:00:00Z' }),
    toLead({ id: 'd' }),
  ];
  it('counts new leads per day, oldest first', () => {
    expect(leadTrend(leads)).toEqual([{ label: 'Dec 8', value: 1 }, { label: 'Dec 9', value: 2 }]);
    expect(leadTrend([])).toEqual([]);
  });
  it('orders activity newest first and skips records without a timestamp', () => {
    const a = recentActivity(leads, [toConversation(CONVERSATION_DETAIL)], [toAppointment(APPOINTMENT)]);
    expect(a.map((x) => x.id)).toEqual(['conv-' + CONVERSATION_DETAIL.id, 'lead-c', 'appt-' + APPOINTMENT.id, 'lead-b', 'lead-a']);
  });
  it('diffs only changed fields for PATCH bodies', () => {
    expect(changed({ a: 1, b: ['x'], c: null as string | null }, { a: 1, b: ['x', 'y'], c: null })).toEqual({ b: ['x', 'y'] });
  });
});

describe('format', () => {
  it('formats money and budget ranges', () => {
    expect(money(900000)).toBe('$900,000');
    expect(money(null)).toBe('—');
    expect(budget(null, 900000)).toBe('Up to $900,000');
    expect(budget(null, null)).toBe('—');
  });
  it('detects upcoming appointments', () => {
    const now = Date.parse('2026-12-10T00:00:00Z');
    expect(isUpcoming('2026-12-11T00:00:00Z', now)).toBe(true);
    expect(isUpcoming('2026-12-09T00:00:00Z', now)).toBe(false);
    expect(isUpcoming(null, now)).toBe(false);
  });
});
