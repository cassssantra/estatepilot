/**
 * ISOLATED DEVELOPMENT FALLBACK — NOT REAL LISTINGS, NOT THE BACKEND SEED.
 *
 * Loaded lazily (dynamic import) and ONLY when the backend is unreachable AND
 * VITE_ENABLE_DEMO_FALLBACK=true. Nothing else in the app imports this file.
 * Every consumer renders <OfflineBanner isDemo /> whenever this data is shown.
 * Slots and chat are intentionally NOT mocked: booking and AI replies require the backend.
 */
import type { Page, Property, PropertyFilters } from '../api/types';

const ph = (n: number) => `/assets/placeholders/property-${n}.svg`;
const DISCLAIMER = 'Offline development placeholder — fictional, not a real listing.';

const base = {
  city: 'Miami',
  amenities: [] as string[],
  status: 'available' as const,
  isFeatured: true,
  isDemo: true,
  demoDisclaimer: DISCLAIMER,
};

export const MOCK_PROPERTIES: Property[] = [
  {
    ...base,
    id: 'mock-1',
    title: 'Bayfront Residence (Offline Placeholder)',
    description: 'Fictional placeholder shown only while the API is unreachable in development.',
    price: 1850000,
    propertyType: 'villa',
    listingType: 'sale',
    bedrooms: 4,
    bathrooms: 4,
    areaSqft: 3600,
    locality: 'Waterfront District',
    address: '100 Demo Bay Drive',
    images: [ph(1)],
  },
  {
    ...base,
    id: 'mock-2',
    title: 'Skyline Condo (Offline Placeholder)',
    description: 'Fictional placeholder shown only while the API is unreachable in development.',
    price: 820000,
    propertyType: 'condo',
    listingType: 'sale',
    bedrooms: 2,
    bathrooms: 2,
    areaSqft: 1250,
    locality: 'Downtown',
    address: '200 Demo Tower Avenue',
    images: [ph(2)],
  },
  {
    ...base,
    id: 'mock-3',
    title: 'Garden Townhome (Offline Placeholder)',
    description: 'Fictional placeholder shown only while the API is unreachable in development.',
    price: 640000,
    propertyType: 'townhouse',
    listingType: 'sale',
    bedrooms: 3,
    bathrooms: 3,
    areaSqft: 1900,
    locality: 'Gardens',
    address: '300 Demo Palm Lane',
    images: [ph(3)],
  },
];

export function mockPropertyPage(f: PropertyFilters): Page<Property> {
  const all = MOCK_PROPERTIES.filter((p) => {
    if (f.propertyType && p.propertyType !== f.propertyType) return false;
    if (f.listingType && p.listingType !== f.listingType) return false;
    if (f.minPrice != null && p.price < f.minPrice) return false;
    if (f.maxPrice != null && p.price > f.maxPrice) return false;
    if (f.bedrooms != null && (p.bedrooms ?? 0) < f.bedrooms) return false;
    if (f.q && !`${p.title} ${p.locality}`.toLowerCase().includes(f.q.toLowerCase())) return false;
    return true;
  });
  return { items: all, total: all.length, page: 1, pageSize: all.length || 1, totalPages: 1 };
}

export const findMockProperty = (id: string): Property | undefined => MOCK_PROPERTIES.find((p) => p.id === id);
