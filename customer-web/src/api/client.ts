import axios, { AxiosError } from 'axios';
import { API_BASE_URL, DEMO_FALLBACK_ENABLED } from './config';
import { toAppointment, toChatReply, toPage, toProperty, toSlotsResult } from './adapters';
import {
  ApiError,
  type AppointmentSummary,
  type BookingRequest,
  type ChatReply,
  type Page,
  type Property,
  type PropertyFilters,
  type SlotsResult,
} from './types';

export { API_BASE_URL, DEMO_FALLBACK_ENABLED };

const http = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: { Accept: 'application/json' },
});

/** Standard backend error envelope: { error: { code, message, details } }. */
interface ErrorEnvelope {
  error?: { code?: string; message?: string; details?: unknown };
  detail?: unknown; // FastAPI default, in case a response bypasses the envelope
}

function mapError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;
  if (axios.isCancel(err)) return new ApiError('offline', 'Request cancelled.');
  const e = err as AxiosError<ErrorEnvelope>;
  if (!e.response) return new ApiError('offline', 'The concierge service is unreachable right now.');

  const status = e.response.status;
  const body = e.response.data;
  const code = body?.error?.code;
  const message =
    body?.error?.message ?? (typeof body?.detail === 'string' ? body.detail : undefined);

  if (status === 409 || code === 'APPOINTMENT_CONFLICT') {
    return new ApiError('conflict', message ?? 'That time is no longer available.', status, code);
  }
  if (status === 404) return new ApiError('not_found', message ?? 'Not found.', status, code);
  if (status === 400 || status === 422) {
    return new ApiError('validation', message ?? 'Please check your details and try again.', status, code);
  }
  return new ApiError('server', 'The server hit a problem. Please try again.', status, code);
}

async function call<T>(fn: () => Promise<T>): Promise<T> {
  try {
    return await fn();
  } catch (e) {
    throw mapError(e);
  }
}

export interface SlotQuery {
  propertyId?: string | null;
  /** YYYY-MM-DD. When omitted the backend returns its default window (next 3 days). */
  startDate?: string;
  endDate?: string;
}

export const api = {
  /** GET /properties -> PaginatedResponse[PropertyResponse] */
  listProperties(filters: PropertyFilters = {}, signal?: AbortSignal): Promise<Page<Property>> {
    const params: Record<string, string | number | boolean> = {
      // Customer site only lists purchasable inventory unless a caller asks otherwise.
      status: filters.status ?? 'available',
      page: filters.page ?? 1,
      page_size: filters.pageSize ?? 12,
    };
    if (filters.q) params.search = filters.q;
    if (filters.city) params.city = filters.city;
    if (filters.locality) params.locality = filters.locality;
    if (filters.propertyType) params.property_type = filters.propertyType;
    if (filters.listingType) params.listing_type = filters.listingType;
    if (filters.minPrice != null) params.min_price = filters.minPrice;
    if (filters.maxPrice != null) params.max_price = filters.maxPrice;
    if (filters.bedrooms != null) params.bedrooms = filters.bedrooms;
    if (filters.isFeatured != null) params.is_featured = filters.isFeatured;
    if (filters.sortBy) params.sort_by = filters.sortBy;
    if (filters.sortOrder) params.sort_order = filters.sortOrder;
    return call(async () => {
      const { data } = await http.get('/properties', { params, signal });
      return toPage(data, toProperty);
    });
  },

  /** GET /properties/{id} -> PropertyResponse */
  getProperty(id: string, signal?: AbortSignal): Promise<Property> {
    return call(async () => {
      const { data } = await http.get(`/properties/${encodeURIComponent(id)}`, { signal });
      return toProperty(data);
    });
  },

  /** GET /appointments/available-slots -> { timezone, property_id, slots[] } */
  getAvailableSlots(query: SlotQuery = {}, signal?: AbortSignal): Promise<SlotsResult> {
    const params: Record<string, string> = {};
    if (query.propertyId) params.property_id = query.propertyId;
    if (query.startDate) params.start_date = query.startDate;
    if (query.endDate) params.end_date = query.endDate;
    return call(async () => {
      const { data } = await http.get('/appointments/available-slots', { params, signal });
      return toSlotsResult(data);
    });
  },

  /** POST /appointments (201) -> AppointmentResponse; 409 APPOINTMENT_CONFLICT on double-booking. */
  bookAppointment(req: BookingRequest): Promise<AppointmentSummary> {
    // Backend revalidates + persists; UI must only show confirmation on success.
    return call(async () => {
      const { data } = await http.post('/appointments', {
        property_id: req.propertyId ?? null,
        lead_id: req.leadId ?? null,
        conversation_id: req.conversationId ?? null,
        scheduled_start: req.slot.start,
        scheduled_end: req.slot.end,
        visitor_name: req.visitorName || null,
        visitor_email: req.visitorEmail || null,
        visitor_phone: req.visitorPhone || null,
        follow_up_consent: Boolean(req.followUpConsent),
        notes: req.notes || null,
      });
      const appt = toAppointment(data);
      if (!appt) throw new ApiError('server', 'Booking response was not understood.');
      return appt;
    });
  },

  /** POST /chat/message (200) */
  sendChat(message: string, conversationId: string | null): Promise<ChatReply> {
    return call(async () => {
      const { data } = await http.post('/chat/message', {
        conversation_id: conversationId,
        message,
      });
      return toChatReply(data);
    });
  },

  /** GET /health — handy for diagnostics. */
  health(signal?: AbortSignal): Promise<{ status: string; database: string; demoMode: boolean }> {
    return call(async () => {
      const { data } = await http.get('/health', { signal });
      return { status: String(data?.status), database: String(data?.database), demoMode: data?.demo_mode === true };
    });
  },
};
