/**
 * UI-facing types. These are what components consume.
 * Raw backend payloads (CONTRACT_HANDOFF.md, Agent 1) are mapped into these in `adapters.ts`.
 */

export type PropertyStatus = 'available' | 'under_offer' | 'sold' | 'rented' | 'off_market';
export type ListingType = 'sale' | 'rent';

export interface Property {
  id: string;
  title: string;
  description: string;
  price: number;
  /** Backend enum value, e.g. `condo`, `single_family` (see PROPERTY_TYPES in lib/format). */
  propertyType: string;
  listingType: ListingType;
  bedrooms: number | null;
  bathrooms: number | null;
  areaSqft: number | null;
  city: string;
  locality: string;
  address: string;
  /** Backend `image_urls`. May be relative paths (e.g. `/assets/demo/x.jpg`); resolve with resolveImageUrl. */
  images: string[];
  amenities: string[];
  status: PropertyStatus;
  isFeatured: boolean;
  isDemo: boolean;
  demoDisclaimer: string;
  createdAt?: string;
  updatedAt?: string;
}

export interface PropertyFilters {
  /** Sent as `search`. */
  q?: string;
  propertyType?: string;
  listingType?: ListingType;
  minPrice?: number;
  maxPrice?: number;
  bedrooms?: number;
  city?: string;
  locality?: string;
  isFeatured?: boolean;
  /** Defaults to 'available' on the listings page; omit for no status filter. */
  status?: PropertyStatus;
  page?: number;
  pageSize?: number;
  sortBy?: 'price' | 'created_at' | 'bedrooms' | 'area_sqft';
  sortOrder?: 'asc' | 'desc';
}

/** Mirrors the backend PaginatedResponse envelope. */
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface Slot {
  start: string; // ISO datetime (UTC) — backend `scheduled_start`
  end: string; // ISO datetime (UTC) — backend `scheduled_end`
  /** Backend-formatted label in agency timezone, when provided. */
  displayLabel?: string;
  /** IANA timezone the slot should be shown in (agency timezone). */
  timezone?: string;
}

export interface SlotsResult {
  timezone: string;
  slots: Slot[];
}

export type LeadCategory = 'Hot' | 'Warm' | 'Cold';

export interface LeadSummary {
  leadId: string;
  score: number;
  category: LeadCategory;
  intent?: string;
  followUpConsent?: boolean;
}

export interface AppointmentSummary {
  id: string;
  propertyId: string | null;
  start: string;
  end: string;
  /** pending | confirmed | completed | cancelled | rescheduled */
  status: string;
  leadId?: string | null;
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  recommendations?: Property[];
  slots?: Slot[];
  appointment?: AppointmentSummary | null;
  leadId?: string | null;
  error?: boolean;
}

export interface ChatReply {
  conversationId: string;
  assistantMessage: string;
  recommendations: Property[];
  slots: Slot[];
  lead: LeadSummary | null;
  appointment: AppointmentSummary | null;
}

export interface BookingRequest {
  slot: Slot;
  propertyId?: string | null;
  conversationId?: string | null;
  leadId?: string | null;
  visitorName?: string;
  visitorEmail?: string;
  visitorPhone?: string;
  followUpConsent?: boolean;
  notes?: string;
}

export type ApiErrorKind = 'offline' | 'conflict' | 'validation' | 'not_found' | 'server';

export class ApiError extends Error {
  kind: ApiErrorKind;
  status?: number;
  /** Backend error code from `{error:{code}}`, e.g. APPOINTMENT_CONFLICT. */
  code?: string;
  constructor(kind: ApiErrorKind, message: string, status?: number, code?: string) {
    super(message);
    this.kind = kind;
    this.status = status;
    this.code = code;
  }
}
