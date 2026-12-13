/** Spins up a tiny fake backend that mimics CONTRACT_HANDOFF.md and exercises src/api/client.ts. */
import http from 'node:http';
import assert from 'node:assert/strict';

const seen: string[] = [];
const server = http.createServer((req, res) => {
  const url = new URL(req.url ?? '/', 'http://x');
  seen.push(`${req.method} ${url.pathname}${url.search}`);
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', () => {
    const send = (code: number, obj: unknown) => { res.writeHead(code, { 'content-type': 'application/json' }); res.end(JSON.stringify(obj)); };
    const prop = { id: 'p1', title: 'T', price: 1, property_type: 'condo', listing_type: 'sale', status: 'available', image_urls: [] };
    if (url.pathname === '/api/v1/properties') return send(200, { items: [prop], total: 1, page: 1, page_size: 12, total_pages: 1 });
    if (url.pathname === '/api/v1/properties/missing') return send(404, { error: { code: 'NOT_FOUND', message: 'Property not found', details: null } });
    if (url.pathname === '/api/v1/appointments/available-slots')
      return send(200, { timezone: 'America/New_York', property_id: null, slots: [{ scheduled_start: '2026-12-12T14:00:00Z', scheduled_end: '2026-12-12T15:00:00Z', display_label: 'l', available: true }] });
    if (url.pathname === '/api/v1/appointments') {
      const b = JSON.parse(body);
      if (b.visitor_name === 'Conflict') return send(409, { error: { code: 'APPOINTMENT_CONFLICT', message: 'The requested viewing slot is no longer available.', details: null } });
      if (b.visitor_name === 'Invalid') return send(422, { error: { code: 'VALIDATION_ERROR', message: 'Invalid email', details: [] } });
      assert.equal(b.follow_up_consent, false); assert.equal(b.lead_id, 'l1');
      return send(201, { id: 'a1', property_id: null, lead_id: 'l1', scheduled_start: b.scheduled_start, scheduled_end: b.scheduled_end, status: 'pending' });
    }
    if (url.pathname === '/api/v1/chat/message') {
      const b = JSON.parse(body); assert.equal(b.conversation_id, null);
      return send(200, { conversation_id: 'c1', assistant_message: 'hello', recommendations: [prop], lead: { lead_id: 'l1', score: 10, category: 'Cold', intent: 'unknown', follow_up_consent: false }, appointment: null, available_slots: [] });
    }
    send(500, { error: { code: 'INTERNAL_ERROR', message: 'boom', details: null } });
  });
});

await new Promise<void>((r) => server.listen(18765, r));


const { api } = await import('../src/api/client');

const props = await api.listProperties({ q: 'bay', propertyType: 'condo', listingType: 'sale', minPrice: 1, bedrooms: 2, page: 2 });
assert.equal(props.total, 1);
const slots = await api.getAvailableSlots({ propertyId: 'p1', startDate: '2026-12-12', endDate: '2026-12-14' });
assert.equal(slots.slots.length, 1);
const slot = slots.slots[0];
const appt = await api.bookAppointment({ slot, propertyId: null, leadId: 'l1', conversationId: null, visitorName: 'Ok' });
assert.equal(appt.status, 'pending');
await assert.rejects(api.bookAppointment({ slot, visitorName: 'Conflict' }), (e: any) => e.kind === 'conflict' && e.code === 'APPOINTMENT_CONFLICT');
await assert.rejects(api.bookAppointment({ slot, visitorName: 'Invalid' }), (e: any) => e.kind === 'validation' && e.message === 'Invalid email');
await assert.rejects(api.getProperty('missing'), (e: any) => e.kind === 'not_found');
const chat = await api.sendChat('hi', null);
assert.equal(chat.lead?.leadId, 'l1');
console.log(seen.join('\n'));
server.close();
console.log('client check: OK');
