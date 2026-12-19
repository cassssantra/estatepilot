import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { http } from '../api/client';
import { clearToken, getToken, onAuthExpired, setToken } from './session';

interface AuthState {
  /** true while a stored token is being validated on first load. */
  checking: boolean;
  username: string | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [username, setUsername] = useState<string | null>(null);
  const [checking, setChecking] = useState<boolean>(() => getToken() !== null);

  // Validate any stored token once on load.
  useEffect(() => {
    if (!getToken()) return;
    let cancelled = false;
    http
      .get<{ username: string }>('/auth/me')
      .then((r) => !cancelled && setUsername(r.data.username))
      .catch(() => clearToken())
      .finally(() => !cancelled && setChecking(false));
    return () => {
      cancelled = true;
    };
  }, []);

  // Any 401 from the API (expired token) signs the user out.
  useEffect(
    () =>
      onAuthExpired(() => {
        clearToken();
        setUsername(null);
      }),
    [],
  );

  const login = useCallback(async (user: string, password: string) => {
    const r = await http.post<{ access_token: string; username: string }>('/auth/login', {
      username: user,
      password,
    });
    setToken(r.data.access_token);
    setUsername(r.data.username);
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setUsername(null);
  }, []);

  const value = useMemo(() => ({ checking, username, login, logout }), [checking, username, login, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthState {
  const v = useContext(Ctx);
  if (!v) throw new Error('useAuth must be used inside <AuthProvider>');
  return v;
}
