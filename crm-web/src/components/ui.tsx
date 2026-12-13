import { useEffect, useRef, type ReactNode } from 'react';
import { AlertTriangle, ChevronLeft, ChevronRight, Inbox, Loader2, ShieldCheck, ShieldOff, X } from 'lucide-react';
import type { LeadCategory } from '../api/types';

/* ---------- Badges ---------- */

const catStyle: Record<LeadCategory, string> = {
  Hot: 'bg-red-500/15 text-red-300 border-red-400/40',
  Warm: 'bg-amber-500/15 text-amber-200 border-amber-400/40',
  Cold: 'bg-sky-500/15 text-sky-200 border-sky-400/40',
};

/** Lead temperature. Visually distinct (pill) from ConsentBadge (shield + outline). */
export function CategoryBadge({ category }: { category: LeadCategory }) {
  return <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-bold ${catStyle[category]}`}>{category}</span>;
}

/** Follow-up permission. Separate from temperature; never implied by contact details. */
export function ConsentBadge({ consent }: { consent: boolean }) {
  return consent ? (
    <span className="inline-flex items-center gap-1 rounded-md border border-emerald-400/40 bg-emerald-500/10 px-2 py-0.5 text-xs font-semibold text-emerald-300">
      <ShieldCheck className="h-3.5 w-3.5" aria-hidden /> Follow-up OK
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 rounded-md border border-slate-600 px-2 py-0.5 text-xs font-semibold text-muted">
      <ShieldOff className="h-3.5 w-3.5" aria-hidden /> No consent
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase();
  const tone =
    ['available', 'confirmed', 'active', 'qualified', 'closed_won'].includes(s)
      ? 'border-emerald-400/40 text-emerald-300'
      : ['sold', 'completed', 'rented', 'viewing_scheduled', 'contacted'].includes(s)
        ? 'border-electric/50 text-electric'
        : ['cancelled', 'closed_lost', 'off_market', 'archived'].includes(s)
          ? 'border-red-400/40 text-red-300'
          : 'border-gold/50 text-gold';
  return <span className={`inline-flex rounded-md border px-2 py-0.5 text-xs font-semibold capitalize ${tone}`}>{status.replace(/_/g, ' ')}</span>;
}

export function ScoreBar({ score }: { score: number }) {
  const pct = Math.max(0, Math.min(100, score));
  return (
    <div className="flex items-center gap-2" title={`Score ${pct}/100`}>
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-600" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Lead score">
        <div className="h-full rounded-full bg-electric" style={{ width: `${pct}%` }} />
      </div>
      <span className="w-7 text-sm font-semibold tabular-nums">{pct}</span>
    </div>
  );
}

/* ---------- States ---------- */

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 p-10 text-sm text-muted" role="status">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center gap-3 p-10 text-center" role="alert">
      <AlertTriangle className="h-6 w-6 text-red-300" />
      <p className="max-w-md text-sm text-red-200">{message}</p>
      {onRetry && (
        <button className="btn-ghost" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="flex flex-col items-center gap-2 p-10 text-center">
      <Inbox className="h-6 w-6 text-muted" />
      <p className="text-sm font-semibold">{title}</p>
      {hint && <p className="max-w-md text-xs text-muted">{hint}</p>}
    </div>
  );
}

/** Renders loading / error / empty / content for a list-like async result. */
export function AsyncBoundary({
  loading,
  error,
  onRetry,
  empty,
  emptyTitle,
  emptyHint,
  children,
}: {
  loading: boolean;
  error: string | null;
  onRetry?: () => void;
  empty: boolean;
  emptyTitle: string;
  emptyHint?: string;
  children: ReactNode;
}) {
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (loading && empty) return <Loading />;
  if (empty) return <EmptyState title={emptyTitle} hint={emptyHint} />;
  return <div className={loading ? 'opacity-60 transition-opacity' : ''}>{children}</div>;
}

/* ---------- Layout bits ---------- */

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {actions}
    </div>
  );
}

export function StatCard({ label, value, hint, accent }: { label: string; value: ReactNode; hint?: string; accent?: string }) {
  return (
    <div className="card p-4">
      <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
      <p className={`mt-2 text-3xl font-extrabold tabular-nums ${accent ?? ''}`}>{value}</p>
      {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
    </div>
  );
}

export function Pagination({
  page,
  pageSize,
  total,
  totalPages,
  onPage,
}: {
  page: number;
  pageSize: number;
  total: number;
  /** `total_pages` from the pagination envelope; computed when omitted. */
  totalPages?: number;
  onPage: (p: number) => void;
}) {
  const pages = Math.max(1, totalPages ?? Math.ceil(total / pageSize));
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);
  return (
    <nav className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-600/60 px-4 py-3 text-sm" aria-label="Pagination">
      <span className="text-muted">
        {from}–{to} of {total}
      </span>
      <div className="flex items-center gap-2">
        <button className="btn-ghost" disabled={page <= 1} onClick={() => onPage(page - 1)} aria-label="Previous page">
          <ChevronLeft className="h-4 w-4" />
        </button>
        <span className="tabular-nums">
          Page {page} / {pages}
        </span>
        <button className="btn-ghost" disabled={page >= pages} onClick={() => onPage(page + 1)} aria-label="Next page">
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </nav>
  );
}

/* ---------- Modal (accessible: focus, Esc, labelled) ---------- */

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    ref.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      prev?.focus();
    };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-40 flex items-start justify-center overflow-y-auto bg-black/60 p-4 sm:p-10" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className="card w-full max-w-2xl p-6 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold">{title}</h2>
          <button aria-label="Close" onClick={onClose} className="rounded p-1 text-muted hover:text-warm">
            <X className="h-5 w-5" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Field({ label, htmlFor, error, children }: { label: string; htmlFor: string; error?: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="label">
        {label}
      </label>
      {children}
      {error && (
        <p id={`${htmlFor}-err`} className="mt-1 text-xs text-red-300" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
