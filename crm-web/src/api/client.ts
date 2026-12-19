import axios from 'axios';
import { getToken, notifyAuthExpired } from '../auth/session';

const baseURL = (import.meta.env.VITE_API_BASE_URL as string | undefined) || '/api/v1';

export const http = axios.create({
  baseURL,
  timeout: 15000,
  headers: { Accept: 'application/json' },
});

// Attach the admin session token to every request.
http.interceptors.request.use((config) => {
  const t = getToken();
  if (t) config.headers.Authorization = `Bearer ${t}`;
  return config;
});

// A 401 on any non-login call means the session expired: sign the user out.
http.interceptors.response.use(
  (r) => r,
  (err) => {
    if (axios.isAxiosError(err) && err.response?.status === 401 && !String(err.config?.url).includes('/auth/login')) {
      notifyAuthExpired();
    }
    return Promise.reject(err);
  },
);

type Obj = Record<string, unknown>;
const isObj = (v: unknown): v is Obj => typeof v === 'object' && v !== null && !Array.isArray(v);

/** FastAPI / Pydantic validation items: [{loc: ["body","price"], msg: "..."}] -> "price: ...". */
function validationText(details: unknown): string | null {
  if (!Array.isArray(details) || details.length === 0) return null;
  return details
    .map((x) => {
      if (!isObj(x)) return String(x);
      const loc = Array.isArray(x.loc) ? x.loc.filter((p) => p !== 'body' && p !== 'query').join('.') : '';
      const msg = String(x.msg ?? x.message ?? '');
      return loc ? `${loc}: ${msg}` : msg;
    })
    .filter(Boolean)
    .join('; ');
}

/** Contract error envelope: { error: { code, message, details } }. */
function envelope(data: unknown): { code: string | null; message: string | null; details: unknown } | null {
  if (!isObj(data) || !isObj(data.error)) return null;
  const e = data.error;
  return {
    code: typeof e.code === 'string' ? e.code : null,
    message: typeof e.message === 'string' ? e.message : null,
    details: e.details,
  };
}

/** Contract error code (e.g. "APPOINTMENT_CONFLICT", "VALIDATION_ERROR"), or null. */
export function errorCode(err: unknown): string | null {
  return axios.isAxiosError(err) ? (envelope(err.response?.data)?.code ?? null) : null;
}

/** Turns any failure into a short, user-safe message. Never surfaces stack traces. */
export function errorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (!err.response) return 'Cannot reach the backend. Check that the API is running and VITE_API_BASE_URL is correct.';
    const { status, data } = err.response;
    const env = envelope(data);
    if (env) {
      const fields = validationText(env.details);
      if (env.message && fields) return `${env.message} (${fields})`;
      if (env.message) return env.message;
      if (fields) return fields;
    }
    // Fallback for responses that bypass the contract envelope (e.g. a proxy or raw FastAPI `detail`).
    const detail = isObj(data) ? data.detail : undefined;
    if (typeof detail === 'string') return detail;
    const fields = validationText(detail);
    if (fields) return fields;
    if (status === 400) return 'The request was rejected. Check the values and try again.';
    if (status === 404) return 'Not found. The record may have been deleted.';
    if (status === 409) return 'That time slot is no longer available.';
    if (status === 422) return 'Validation failed. Check the highlighted fields.';
    if (status >= 500) return 'The server reported an error. Try again shortly.';
    return `Request failed (${status}).`;
  }
  return err instanceof Error ? err.message : 'Something went wrong.';
}
