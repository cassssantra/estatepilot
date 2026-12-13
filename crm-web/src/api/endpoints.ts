import { http } from './client';
import {
  appointmentPatchToWire,
  leadPatchToWire,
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
} from './adapters';
import type {
  Appointment,
  AppointmentPatch,
  Conversation,
  DashboardOverview,
  Lead,
  LeadDetail,
  LeadPatch,
  LeadStats,
  ListParams,
  Page,
  Property,
  PropertyInput,
  SlotList,
} from './types';

/** Maps UI list params to the contract's query params. Unset values are dropped. */
export function query(p: ListParams = {}): Record<string, string | number> {
  const out: Record<string, string | number> = {};
  const { page, pageSize, search, sort, order, ...filters } = p;
  if (page) out.page = page;
  if (pageSize) out.page_size = pageSize;
  if (search) out.search = search;
  if (sort) out.sort_by = sort;
  if (order) out.sort_order = order;
  for (const [k, v] of Object.entries(filters)) if (v !== undefined && v !== '') out[k] = v;
  return out;
}

/**
 * AppointmentResponse has `property_id` but no title, so titles are looked up once per
 * property via GET /crm/properties/{id}. A failed lookup (e.g. deleted property) yields null.
 */
const titleCache = new Map<string, Promise<string | null>>();
function propertyTitle(id: string): Promise<string | null> {
  let hit = titleCache.get(id);
  if (!hit) {
    hit = http
      .get(`/crm/properties/${id}`)
      .then((r) => toProperty(r.data).title)
      .catch(() => {
        titleCache.delete(id);
        return null;
      });
    titleCache.set(id, hit);
  }
  return hit;
}

async function withPropertyTitles(rows: Appointment[]): Promise<Appointment[]> {
  return Promise.all(
    rows.map(async (a) => (a.propertyTitle || !a.propertyId ? a : { ...a, propertyTitle: await propertyTitle(a.propertyId) })),
  );
}

export const api = {
  /* ---- Dashboard ---- */
  overview: async (): Promise<DashboardOverview> => {
    const o = toOverview((await http.get('/crm/dashboard/overview')).data);
    return { ...o, upcomingAppointments: await withPropertyTitles(o.upcomingAppointments) };
  },

  /* ---- Leads (no create / delete in the contract) ---- */
  leads: async (p?: ListParams): Promise<Page<Lead>> =>
    toPage((await http.get('/crm/leads', { params: query(p) })).data, toLead, p),
  leadStats: async (): Promise<LeadStats> => toStats((await http.get('/crm/leads/stats')).data),
  lead: async (id: string): Promise<LeadDetail> => {
    const d = toLeadDetail((await http.get(`/crm/leads/${id}`)).data);
    return { ...d, appointments: await withPropertyTitles(d.appointments) };
  },
  updateLead: async (id: string, patch: LeadPatch): Promise<Lead> =>
    toLead((await http.patch(`/crm/leads/${id}`, leadPatchToWire(patch))).data),

  /* ---- Conversations (read-only in the contract) ---- */
  conversations: async (p?: ListParams): Promise<Page<Conversation>> =>
    toPage((await http.get('/crm/conversations', { params: query(p) })).data, toConversation, p),
  conversation: async (id: string): Promise<Conversation> =>
    toConversation((await http.get(`/crm/conversations/${id}`)).data),

  /* ---- Properties ---- */
  properties: async (p?: ListParams): Promise<Page<Property>> =>
    toPage((await http.get('/crm/properties', { params: query(p) })).data, toProperty, p),
  property: async (id: string): Promise<Property> => toProperty((await http.get(`/crm/properties/${id}`)).data),
  propertyTitle,
  createProperty: async (input: PropertyInput): Promise<Property> =>
    toProperty((await http.post('/crm/properties', propertyToWire(input))).data),
  updateProperty: async (id: string, input: Partial<PropertyInput>): Promise<Property> => {
    titleCache.delete(id);
    return toProperty((await http.patch(`/crm/properties/${id}`, propertyToWire(input))).data);
  },
  deleteProperty: async (id: string): Promise<void> => {
    await http.delete(`/crm/properties/${id}`);
    titleCache.delete(id);
  },

  /* ---- Appointments (no CRM create in the contract; booking is the customer API) ---- */
  appointments: async (p?: ListParams): Promise<Page<Appointment>> => {
    const page = toPage((await http.get('/crm/appointments', { params: query(p) })).data, toAppointment, p);
    return { ...page, items: await withPropertyTitles(page.items) };
  },
  updateAppointment: async (id: string, patch: AppointmentPatch): Promise<Appointment> =>
    toAppointment((await http.patch(`/crm/appointments/${id}`, appointmentPatchToWire(patch))).data),
  deleteAppointment: async (id: string): Promise<void> => {
    await http.delete(`/crm/appointments/${id}`);
  },
  /** Customer API, reused by the CRM reschedule dialog. */
  availableSlots: async (p: { date: string; propertyId?: string | null }): Promise<SlotList> =>
    toSlots(
      (await http.get('/appointments/available-slots', { params: { date: p.date, ...(p.propertyId ? { property_id: p.propertyId } : {}) } })).data,
    ),
};
