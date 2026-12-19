/** Admin session token storage. sessionStorage: cleared when the browser tab is closed. */
const KEY = 'estatepilot.crm.token';
const EVENT = 'estatepilot:auth-expired';

export function getToken(): string | null {
  try {
    return sessionStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string): void {
  try {
    sessionStorage.setItem(KEY, token);
  } catch {
    /* storage unavailable: session will not persist across reloads */
  }
}

export function clearToken(): void {
  try {
    sessionStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}

export function notifyAuthExpired(): void {
  window.dispatchEvent(new Event(EVENT));
}

export function onAuthExpired(cb: () => void): () => void {
  window.addEventListener(EVENT, cb);
  return () => window.removeEventListener(EVENT, cb);
}
