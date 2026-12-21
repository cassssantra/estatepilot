import { ASSET_BASE_URL } from '../api/config';
import type { Property } from '../api/types';

const photo = (name: string) => `/assets/photography/${name}.jpg`;
export const PHOTOS = {
  sunset: photo('hero-sunset'), dusk: photo('hero-dusk'), miami: photo('miami'),
  night: photo('city-night'), villa: photo('villa'), interior: photo('interior'),
  condo: photo('condo'), apartment: photo('apartment'), penthouse: photo('penthouse'),
  cityInterior: photo('city-interior'), bedroom: photo('bedroom'),
};

/** Stock photography is illustrative, never evidence of an actual listing. */
export const ASSETS = {
  hero: { generated: PHOTOS.sunset, placeholder: PHOTOS.dusk },
  featured: [
    { generated: PHOTOS.villa, placeholder: PHOTOS.villa },
    { generated: PHOTOS.condo, placeholder: PHOTOS.condo },
    { generated: PHOTOS.apartment, placeholder: PHOTOS.apartment },
  ],
  propertyFallback: '/assets/placeholders/property-1.svg',
} as const;

export function propertyPhoto(p: Property, index = 0): string {
  // Stable across cards, recommendations and detail pages. Real backend images take priority.
  if (!p.isDemo) return ASSETS.propertyFallback;
  const type = p.propertyType.toLowerCase();
  const seed = [...p.id].reduce((sum, char) => sum + char.charCodeAt(0), 0);
  const houses = /villa|townhouse|single_family/.test(type);
  const highRise = /condo|penthouse/.test(type);
  const primary = houses
    ? [PHOTOS.villa, PHOTOS.dusk]
    : highRise ? [PHOTOS.penthouse, PHOTOS.cityInterior] : [PHOTOS.apartment, PHOTOS.condo];
  const main = primary[seed % primary.length];
  const secondary = houses ? PHOTOS.interior : highRise ? PHOTOS.condo : PHOTOS.cityInterior;
  return [main, secondary, PHOTOS.bedroom][index % 3];
}

export function listingImage(src?: string): string | undefined {
  if (!src || /\/assets\/(placeholders|generated)\//i.test(src)) return undefined;
  return src;
}

/** Backend image_urls may be root-relative; resolve to the backend/asset origin. */
export function resolveImageUrl(url: string): string {
  if (!url) return url;
  if (/^(https?:)?\/\//i.test(url) || url.startsWith('data:')) return url;
  if (url.startsWith('/')) return `${ASSET_BASE_URL}${url}`;
  return url;
}
