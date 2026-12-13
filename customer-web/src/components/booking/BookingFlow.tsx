import { useCallback, useEffect, useMemo, useState } from 'react';
import { CalendarDays, ChevronLeft, ChevronRight } from 'lucide-react';
import { api } from '../../api/client';
import { ApiError, type Slot, type SlotsResult } from '../../api/types';
import { dayKey, formatSlotDay, formatSlotTime, slotTzName, cx } from '../../lib/format';
import OfflineBanner from '../ui/OfflineBanner';
import { SlotsSkeleton } from '../ui/Skeletons';
import BookingForm from './BookingForm';

interface Props {
  propertyId?: string | null;
  conversationId?: string | null;
  leadId?: string | null;
}

const WINDOW_DAYS = 3; // matches the backend's default "next 3 days" window

/** YYYY-MM-DD for (today + offsetDays), computed in UTC calendar math to avoid DST drift. */
function isoDate(offsetDays: number): string {
  const d = new Date();
  d.setUTCHours(12, 0, 0, 0);
  d.setUTCDate(d.getUTCDate() + offsetDays);
  return d.toISOString().slice(0, 10);
}

/**
 * Slots come from `GET /appointments/available-slots` only — nothing is fabricated.
 * Window 0 uses the backend default (next 3 days from tomorrow); later windows page forward
 * with `start_date` / `end_date`.
 */
export default function BookingFlow({ propertyId, conversationId, leadId }: Props) {
  const [result, setResult] = useState<SlotsResult | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [chosen, setChosen] = useState<Slot | null>(null);
  const [windowIdx, setWindowIdx] = useState(0);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true);
    setError(null);
    // Window n covers tomorrow + n*3 days .. +2 days.
    const startOffset = 1 + windowIdx * WINDOW_DAYS;
    const query =
      windowIdx === 0
        ? { propertyId }
        : { propertyId, startDate: isoDate(startOffset), endDate: isoDate(startOffset + WINDOW_DAYS - 1) };
    api
      .getAvailableSlots(query, ctrl.signal)
      .then(setResult)
      .catch((e: unknown) => {
        if (!ctrl.signal.aborted) setError(e instanceof ApiError ? e : new ApiError('server', 'Unexpected error'));
      })
      .finally(() => !ctrl.signal.aborted && setLoading(false));
    return () => ctrl.abort();
  }, [propertyId, windowIdx, nonce]);

  const reload = useCallback(() => setNonce((n) => n + 1), []);
  const tz = result?.timezone;

  const byDay = useMemo(() => {
    const map = new Map<string, Slot[]>();
    (result?.slots ?? []).forEach((s) => {
      const k = dayKey(s.start, tz);
      map.set(k, [...(map.get(k) ?? []), s]);
    });
    return [...map.entries()];
  }, [result, tz]);

  const slots = result?.slots ?? [];
  // Cap look-ahead so an empty calendar can't be paged forever.
  const MAX_WINDOW = 8;

  const pager = (
    <div className="mt-5 flex items-center justify-between gap-3">
      <button className="btn-ghost !px-4 !py-2 text-xs" disabled={windowIdx === 0 || loading} onClick={() => setWindowIdx((w) => w - 1)}>
        <ChevronLeft className="h-3.5 w-3.5" aria-hidden /> Earlier
      </button>
      <button
        className="btn-ghost !px-4 !py-2 text-xs"
        disabled={windowIdx >= MAX_WINDOW || loading}
        onClick={() => setWindowIdx((w) => w + 1)}
      >
        Later dates <ChevronRight className="h-3.5 w-3.5" aria-hidden />
      </button>
    </div>
  );

  return (
    <section aria-labelledby="book-heading" className="rounded-3xl border border-white/10 bg-deep p-6">
      <h2 id="book-heading" className="flex items-center gap-2 text-lg font-semibold">
        <CalendarDays className="h-5 w-5 text-gold" aria-hidden /> Request a visit
      </h2>

      {loading && <SlotsSkeleton />}

      {!loading && error && (
        <div className="mt-4">
          <OfflineBanner
            tone={error.kind === 'offline' ? 'offline' : 'error'}
            message={
              error.kind === 'offline'
                ? 'Available times come from our booking service, which is unreachable right now. No times are shown rather than guessing.'
                : error.message
            }
            onRetry={reload}
          />
        </div>
      )}

      {!loading && !error && slots.length === 0 && !chosen && (
        <>
          <p className="mt-4 text-sm text-muted">
            No visit times are open {windowIdx === 0 ? 'in the next few days' : 'in this date range'}.
            {windowIdx < MAX_WINDOW ? ' Try later dates.' : ' Please check back soon.'}
          </p>
          {pager}
        </>
      )}

      {!loading && !error && slots.length > 0 && !chosen && (
        <>
          <div className="mt-5 space-y-5">
            {byDay.map(([day, list]) => (
              <div key={day}>
                <p className="mb-2 text-sm font-semibold">{formatSlotDay(list[0].start, tz)}</p>
                <div className="flex flex-wrap gap-2">
                  {list.map((s) => (
                    <button
                      key={s.start}
                      onClick={() => setChosen(s)}
                      className={cx(
                        'rounded-full border border-white/15 px-4 py-2 text-sm transition',
                        'hover:border-electric hover:bg-electric/10',
                      )}
                    >
                      {formatSlotTime(s.start, tz)}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <p className="mt-4 text-xs text-muted">Times shown in {slotTzName(slots[0].start, tz)} (agency time).</p>
          {pager}
        </>
      )}

      {chosen && (
        <div className="mt-5">
          <BookingForm
            slot={chosen}
            propertyId={propertyId}
            conversationId={conversationId}
            leadId={leadId}
            onCancel={() => setChosen(null)}
            onConflict={() => {
              setChosen(null);
              reload();
            }}
          />
        </div>
      )}
    </section>
  );
}
