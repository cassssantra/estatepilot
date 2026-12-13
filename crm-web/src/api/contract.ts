/**
 * Enumerations published in CONTRACT_HANDOFF.md (Agent 1, FastAPI backend).
 * Keep this file in sync with the contract; pages read their option lists from here.
 */
export const LEAD_CATEGORIES = ['Hot', 'Warm', 'Cold'] as const;
export const LEAD_INTENTS = ['buy', 'rent', 'sell', 'unknown'] as const;
export const LEAD_STATUSES = ['new', 'contacted', 'qualified', 'viewing_scheduled', 'closed_won', 'closed_lost'] as const;
export const LEAD_TIMELINES = ['immediate', '1_3_months', '3_6_months', '6_plus_months', 'exploring'] as const;
export const LEAD_SORT_FIELDS = ['score', 'created_at', 'updated_at', 'budget_max'] as const;

export const PROPERTY_TYPES = ['condo', 'penthouse', 'villa', 'townhouse', 'single_family', 'apartment', 'commercial'] as const;
export const LISTING_TYPES = ['sale', 'rent'] as const;
export const PROPERTY_STATUSES = ['available', 'under_offer', 'sold', 'rented', 'off_market'] as const;
export const PROPERTY_SORT_FIELDS = ['price', 'created_at', 'bedrooms', 'area_sqft'] as const;

export const CONVERSATION_STATUSES = ['active', 'completed', 'archived'] as const;
export const APPOINTMENT_STATUSES = ['pending', 'confirmed', 'completed', 'cancelled', 'rescheduled'] as const;

/** Contract maximum for `page_size`. */
export const MAX_PAGE_SIZE = 100;

const TIMELINE_LABELS: Record<string, string> = {
  immediate: 'Immediate',
  '1_3_months': '1–3 months',
  '3_6_months': '3–6 months',
  '6_plus_months': '6+ months',
  exploring: 'Exploring',
};
export const timelineLabel = (v: string) => TIMELINE_LABELS[v] ?? v.replace(/_/g, ' ');
