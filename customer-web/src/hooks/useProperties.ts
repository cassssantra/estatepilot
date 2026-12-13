import { useCallback, useEffect, useState } from 'react';
import { api, DEMO_FALLBACK_ENABLED } from '../api/client';
import { ApiError, type Page, type Property, type PropertyFilters } from '../api/types';

export interface FetchState<T> {
  data: T | null;
  loading: boolean;
  error: ApiError | null;
  /** True only when isolated offline mock data is being shown (dev fallback). */
  isDemo: boolean;
  reload: () => void;
}

const toApiError = (e: unknown): ApiError => (e instanceof ApiError ? e : new ApiError('server', 'Unexpected error'));

export function useProperties(filters: PropertyFilters): FetchState<Page<Property>> {
  const [state, setState] = useState<Omit<FetchState<Page<Property>>, 'reload'>>({
    data: null,
    loading: true,
    error: null,
    isDemo: false,
  });
  const [nonce, setNonce] = useState(0);
  const key = JSON.stringify(filters);

  useEffect(() => {
    const ctrl = new AbortController();
    setState((s) => ({ ...s, loading: true, error: null }));
    api
      .listProperties(filters, ctrl.signal)
      .then((data) => setState({ data, loading: false, error: null, isDemo: false }))
      .catch(async (e: unknown) => {
        if (ctrl.signal.aborted) return;
        const err = toApiError(e);
        if (err.kind === 'offline' && DEMO_FALLBACK_ENABLED) {
          // Dev-only: mock data lives in its own lazily loaded chunk.
          const { mockPropertyPage } = await import('../mocks/demoProperties');
          if (ctrl.signal.aborted) return;
          setState({ data: mockPropertyPage(filters), loading: false, error: err, isDemo: true });
        } else {
          setState({ data: null, loading: false, error: err, isDemo: false });
        }
      });
    return () => ctrl.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, reload };
}

export function useProperty(id: string | undefined): FetchState<Property> {
  const [state, setState] = useState<Omit<FetchState<Property>, 'reload'>>({
    data: null,
    loading: true,
    error: null,
    isDemo: false,
  });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (!id) return;
    const ctrl = new AbortController();
    setState({ data: null, loading: true, error: null, isDemo: false });
    api
      .getProperty(id, ctrl.signal)
      .then((data) => setState({ data, loading: false, error: null, isDemo: false }))
      .catch(async (e: unknown) => {
        if (ctrl.signal.aborted) return;
        const err = toApiError(e);
        if (err.kind === 'offline' && DEMO_FALLBACK_ENABLED) {
          const { findMockProperty } = await import('../mocks/demoProperties');
          const demo = findMockProperty(id);
          if (ctrl.signal.aborted) return;
          if (demo) {
            setState({ data: demo, loading: false, error: err, isDemo: true });
            return;
          }
        }
        setState({ data: null, loading: false, error: err, isDemo: false });
      });
    return () => ctrl.abort();
  }, [id, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, reload };
}
