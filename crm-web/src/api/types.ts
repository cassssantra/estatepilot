/**
 * UI-facing domain types (camelCase), isolated from the wire format.
 * They mirror the tables and responses in CONTRACT_HANDOFF.md; `adapters.ts` is the
 * ONLY place that knows wire field names.
 */

export type LeadCategory = 'Hot' | 'Warm' | 'Cold';
export type LeadIntent = 'buy' | 'rent' | 'sell' | 'unknown';

export interface Lead {
  id: string;
  name: string | null;
  email: string | null;
  phone: string | null;
  intent: LeadIntent;
  budgetMin: number | null;
  budgetMax: number | null;
  preferredLocation: string | null;
  propertyType: string | null;
  bedrooms: number | null;
  timeline: string | null;
  requirements: string[];
  notes: string | null;
  score: number;
  /** intent / budget / timeline / requirements / contact_consent / engagement -> points. */
  scoreBreakdown: Record<string, number>;
  category: LeadCategory;
  /** Explicit follow-up permission. Independent of category and of contact details. */
  followUpConsent: boolean;
  status: string;
  source: string | null;
  isDemo: boolean;
  createdAt: string | null;
  updatedAt: string | null;
}

/** Every field PATCH /crm/leads/{id} accepts. Score, breakdown and category are recomputed by the backend. */
export type LeadPatch = Partial<
  Pick<
    Lead,
    | 'name'
    | 'email'
    | 'phone'
    | 'intent'
    | 'budgetMin'
    | 'budgetMax'
    | 'preferredLocation'
    | 'propertyType'
    | 'bedrooms'
    | 'timeline'
    | 'requirements'
    | 'notes'
    | 'followUpConsent'
    | 'status'
  >
>;

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system' | string;
  content: string;
  recommendedPropertyIds: string[];
  timestamp: string | null;
}

export interface Conversation {
  id: string;
  leadId: string | null;
  /** From the linked lead summary when the backend includes one. */
  leadName: string | null;
  title: string | null;
  channel: string | null;
  status: string;
  messages: Message[];
  /** null when the summary response carries no count. */
  messageCount: number | null;
  /** Extracted qualification fields, as a flat label -> value map for display. */
  extracted: Record<string, string>;
  createdAt: string | null;
  updatedAt: string | null;
}

export interface Property {
  id: string;
  title: string;
  description: string | null;
  price: number | null;
  propertyType: string | null;
  listingType: string | null;
  bedrooms: number | null;
  bathrooms: number | null;
  areaSqft: number | null;
  city: string | null;
  locality: string | null;
  address: string | null;
  amenities: string[];
  imageUrls: string[];
  status: string;
  isFeatured: boolean;
  isDemo: boolean;
  demoDisclaimer: string | null;
  createdAt: string | null;
  updatedAt: string | null;
}

export interface PropertyInput {
  title: string;
  description: string;
  price: number | null;
  propertyType: string;
  listingType: string;
  bedrooms: number | null;
  bathrooms: number | null;
  areaSqft: number | null;
  city: string;
  locality: string;
  address: string;
  amenities: string[];
  imageUrls: string[];
  status: string;
  isFeatured: boolean;
}

export interface Appointment {
  id: string;
  leadId: string | null;
  conversationId: string | null;
  propertyId: string | null;
  /** Not part of AppointmentResponse: resolved from GET /crm/properties/{id} by endpoints.ts. */
  propertyTitle: string | null;
  start: string | null;
  end: string | null;
  visitorName: string | null;
  visitorEmail: string | null;
  visitorPhone: string | null;
  notes: string | null;
  status: string;
  createdAt: string | null;
  updatedAt: string | null;
}

/** Every field PATCH /crm/appointments/{id} accepts. */
export type AppointmentPatch = Partial<
  Pick<Appointment, 'status' | 'start' | 'end' | 'notes' | 'propertyId' | 'visitorName' | 'visitorEmail' | 'visitorPhone'>
>;

export interface Slot {
  start: string;
  end: string;
  label: string;
  available: boolean;
}

export interface SlotList {
  timezone: string | null;
  slots: Slot[];
}

export interface LeadDetail {
  lead: Lead;
  conversations: Conversation[];
  appointments: Appointment[];
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface ListParams {
  page?: number;
  pageSize?: number;
  search?: string;
  /** Sent as `sort_by`. */
  sort?: string;
  /** Sent as `sort_order`. */
  order?: 'asc' | 'desc';
  [filter: string]: string | number | undefined;
}

export interface Count {
  label: string;
  value: number;
}

export interface TrendPoint {
  label: string;
  value: number;
}

export interface ActivityItem {
  id: string;
  text: string;
  timestamp: string | null;
  href: string | null;
}

export interface DashboardOverview {
  totalLeads: number | null;
  hot: number | null;
  warm: number | null;
  cold: number | null;
  averageLeadScore: number | null;
  totalProperties: number | null;
  availableProperties: number | null;
  totalConversations: number | null;
  upcomingAppointmentsCount: number | null;
  leadsByIntent: Count[];
  propertiesByLocality: Count[];
  recentLeads: Lead[];
  upcomingAppointments: Appointment[];
  demoDisclaimer: string | null;
}

export interface LeadStats {
  total: number | null;
  byCategory: Record<LeadCategory, number | null>;
  byIntent: Count[];
  byStatus: Count[];
  averageScore: number | null;
  consentedCount: number | null;
}
