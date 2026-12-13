/**
 * TEST-ONLY sample payloads, copied from / shaped after CONTRACT_HANDOFF.md.
 * Never import this file from application code.
 */
export const PROPERTY = {
  id: '11111111-1111-4111-8111-111111111111',
  title: 'Brickell Bayfront Glass Residence (Demo)',
  description: 'Demo listing',
  price: 845000.0,
  property_type: 'condo',
  listing_type: 'sale',
  bedrooms: 2,
  bathrooms: 2.0,
  area_sqft: 1340,
  city: 'Miami',
  locality: 'Brickell',
  address: '1450 Demo Brickell Bay Dr, Unit 2402, Miami, FL 33131',
  amenities: ['pool', 'gym'],
  image_urls: ['/assets/demo/brickell-condo-1.jpg'],
  status: 'available',
  is_featured: true,
  is_demo: true,
  demo_disclaimer: 'Fictional demo listing.',
  created_at: '2026-12-01T12:00:00Z',
  updated_at: '2026-12-01T12:00:00Z',
};

export const LEAD = {
  id: '22222222-2222-4222-8222-222222222222',
  name: 'Jordan Rivera',
  email: 'jordan@example.com',
  phone: '+1-305-555-0199',
  intent: 'buy',
  budget_min: null,
  budget_max: 900000.0,
  preferred_location: 'Miami',
  property_type: 'condo',
  bedrooms: 2,
  timeline: '1_3_months',
  requirements: ['bay view', 'parking'],
  notes: 'Prefers weekends',
  score: 78,
  score_breakdown: { intent: 20, budget: 20, timeline: 15, requirements: 8, contact_consent: 10, engagement: 5 },
  category: 'Hot',
  follow_up_consent: true,
  status: 'qualified',
  source: 'ai_chat',
  is_demo: true,
  created_at: '2026-12-09T15:00:00Z',
  updated_at: '2026-12-09T15:10:00Z',
};

export const APPOINTMENT = {
  id: '33333333-3333-4333-8333-333333333333',
  lead_id: LEAD.id,
  conversation_id: '44444444-4444-4444-8444-444444444444',
  property_id: PROPERTY.id,
  scheduled_start: '2026-12-12T14:00:00Z',
  scheduled_end: '2026-12-12T15:00:00Z',
  visitor_name: 'Jordan Rivera',
  visitor_email: 'jordan@example.com',
  visitor_phone: '+1-305-555-0199',
  notes: 'Interested in bay view units',
  status: 'confirmed',
  is_demo: true,
  created_at: '2026-12-09T15:05:00Z',
  updated_at: '2026-12-09T15:05:00Z',
};

export const CONVERSATION_DETAIL = {
  id: '44444444-4444-4444-8444-444444444444',
  lead_id: LEAD.id,
  title: 'Miami condo search',
  channel: 'web_chat',
  status: 'active',
  extracted_fields: { intent: 'buy', budget_max: 900000, bedrooms: null },
  is_demo: true,
  created_at: '2026-12-09T15:00:00Z',
  updated_at: '2026-12-09T19:00:00Z',
  lead: { lead_id: LEAD.id, name: 'Jordan Rivera', score: 78, category: 'Hot', intent: 'buy', follow_up_consent: true },
  messages: [
    { id: 'm1', conversation_id: '44444444-4444-4444-8444-444444444444', role: 'user', content: 'Hi', recommended_property_ids: [], timestamp: '2026-12-09T15:00:00Z' },
    { id: 'm2', conversation_id: '44444444-4444-4444-8444-444444444444', role: 'assistant', content: 'Here is one', recommended_property_ids: [PROPERTY.id], timestamp: '2026-12-09T15:00:05Z' },
  ],
};

export const OVERVIEW = {
  total_leads: 8,
  hot_leads: 3,
  warm_leads: 3,
  cold_leads: 2,
  average_lead_score: 61.5,
  total_properties: 10,
  available_properties: 8,
  total_conversations: 5,
  upcoming_appointments: 3,
  leads_by_category: [{ category: 'Hot', count: 3 }, { category: 'Warm', count: 3 }, { category: 'Cold', count: 2 }],
  leads_by_intent: [{ intent: 'buy', count: 6 }, { intent: 'rent', count: 2 }],
  properties_by_locality: [{ locality: 'Brickell', count: 3 }],
  recent_leads: [LEAD],
  upcoming_appointment_list: [APPOINTMENT],
  demo_disclaimer: 'All metrics reflect fictional Skyline Realty demo records.',
};

export const SLOTS = {
  timezone: 'America/New_York',
  property_id: null,
  slots: [
    { scheduled_start: '2026-12-12T14:00:00Z', scheduled_end: '2026-12-12T15:00:00Z', display_label: 'Sat, Dec 12 · 9:00 AM - 10:00 AM EST', available: true },
    { scheduled_start: '2026-12-12T15:00:00Z', scheduled_end: '2026-12-12T16:00:00Z', display_label: 'Sat, Dec 12 · 10:00 AM - 11:00 AM EST', available: false },
  ],
};
