/** Public, build-time configuration. Never put secrets in VITE_* variables. */

export const API_BASE_URL: string =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';

/** Dev-only: when true, property reads fall back to isolated mock data if the API is unreachable. */
export const DEMO_FALLBACK_ENABLED: boolean =
  String(import.meta.env.VITE_ENABLE_DEMO_FALLBACK ?? 'false') === 'true';

/** Must match the backend `APPOINTMENT_TIMEZONE`. Used only when a response does not carry `timezone`. */
export const AGENCY_TIMEZONE: string =
  (import.meta.env.VITE_AGENCY_TIMEZONE as string | undefined) ?? 'America/New_York';

/**
 * Origin used to resolve root-relative image paths returned by the backend
 * (e.g. `/assets/demo/brickell-condo-1.jpg`). Defaults to the API's origin.
 * If the image is missing there, <SmartImage> falls back to a local placeholder.
 */
export const ASSET_BASE_URL: string = (() => {
  const explicit = import.meta.env.VITE_ASSET_BASE_URL as string | undefined;
  if (explicit) return explicit.replace(/\/$/, '');
  try {
    return new URL(API_BASE_URL, window.location.href).origin;
  } catch {
    return '';
  }
})();

/**
 * Public URL of the CRM dashboard (separate app, `crm-web`). Used by the "Admin Login" tab.
 * Example: https://estatepilot-crm.vercel.app  (dev default: http://localhost:5174)
 */
export const CRM_URL: string = (
  (import.meta.env.VITE_CRM_URL as string | undefined) ?? 'http://localhost:5174'
).replace(/\/$/, '');
