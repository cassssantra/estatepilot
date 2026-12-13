import { ASSET_BASE_URL } from '../api/config';

/**
 * Central asset map. `generated` entries point at public/assets/generated/* and are
 * only used if the file loads; otherwise <SmartImage> falls back to the placeholder.
 * No Higgsfield assets were generated for this build (connector was read-only, 0 credits).
 */
export const ASSETS = {
  hero: {
    generated: '/assets/generated/hero-miami-dusk.webp',
    placeholder: '/assets/placeholders/hero.svg',
  },
  featured: [
    {
      generated: '/assets/generated/featured-villa.webp',
      placeholder: '/assets/placeholders/property-1.svg',
    },
    {
      generated: '/assets/generated/featured-tower.webp',
      placeholder: '/assets/placeholders/property-2.svg',
    },
    {
      generated: '/assets/generated/featured-townhome.webp',
      placeholder: '/assets/placeholders/property-3.svg',
    },
  ],
  propertyFallback: '/assets/placeholders/property-1.svg',
} as const;

/** Backend `image_urls` may be root-relative; point them at the backend/asset origin. */
export function resolveImageUrl(url: string): string {
  if (!url) return url;
  if (/^(https?:)?\/\//i.test(url) || url.startsWith('data:')) return url;
  if (url.startsWith('/')) return `${ASSET_BASE_URL}${url}`;
  return url;
}
