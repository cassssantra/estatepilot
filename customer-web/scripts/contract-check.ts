/**
 * Offline contract check: feeds the exact sample payloads from CONTRACT_HANDOFF.md
 * through the adapters. Run: npm run contract:check
 */
import assert from 'node:assert/strict';
import { toChatReply, toPage, toProperty, toSlotsResult, toAppointment } from '../src/api/adapters';
import { formatSlotDay, formatSlotTime, slotTzName, formatPrice } from '../src/lib/format';

const prop = {
  id: 'p1', title: 'Brickell Bayfront Glass Residence (Demo)', price: 845000.0, property_type: 'condo',
  listing_type: 'sale', bedrooms: 2, bathrooms: 2.0, area_sqft: 1340, city: 'Miami', locality: 'Brickell',
  address: '1450 Demo Brickell Bay Dr', image_urls: ['/assets/demo/brickell-condo-1.jpg'], status: 'available', is_demo: true,
};
const page = toPage({ items: [prop], total: 12, page: 1, page_size: 10, total_pages: 2 }, toProperty);
assert.equal(page.totalPages, 2); assert.equal(page.pageSize, 10); assert.equal(page.items[0].areaSqft, 1340);
assert.equal(page.items[0].images[0], 'http://localhost:8000/assets/demo/brickell-condo-1.jpg');

const slots = toSlotsResult({
  timezone: 'America/New_York', property_id: null,
  slots: [
    { scheduled_start: '2026-12-12T14:00:00Z', scheduled_end: '2026-12-12T15:00:00Z', display_label: 'x', available: true },
    { scheduled_start: '2026-12-12T15:00:00Z', scheduled_end: '2026-12-12T16:00:00Z', display_label: 'y', available: false },
  ],
});
assert.equal(slots.slots.length, 1);
assert.equal(formatSlotTime(slots.slots[0].start, slots.timezone), '9:00 AM');
assert.equal(formatSlotDay(slots.slots[0].start, slots.timezone), 'Sat, Dec 12');
assert.equal(slotTzName(slots.slots[0].start, slots.timezone), 'EST');

const chat = toChatReply({
  conversation_id: 'c1', assistant_message: 'hi', recommendations: [prop],
  lead: { lead_id: 'l1', score: 55, category: 'Warm', intent: 'buy', follow_up_consent: false },
  appointment: null, available_slots: [],
});
assert.equal(chat.lead?.leadId, 'l1'); assert.equal(chat.appointment, null); assert.equal(chat.recommendations.length, 1);

const appt = toAppointment({ id: 'a1', property_id: 'p1', lead_id: null, scheduled_start: '2026-12-12T14:00:00Z', scheduled_end: '2026-12-12T15:00:00Z', status: 'pending' });
assert.equal(appt?.status, 'pending');
assert.equal(formatPrice(2500, 'rent'), '$2,500/mo');
console.log('contract check: OK');
