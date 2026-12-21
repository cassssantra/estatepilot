import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { ChevronLeft, ChevronRight, SearchX } from 'lucide-react';
import { useProperties } from '../hooks/useProperties';
import { useDebouncedValue } from '../hooks/useDebouncedValue';
import { PROPERTY_TYPES } from '../lib/format';
import type { ListingType, PropertyFilters } from '../api/types';
import PropertyCard from '../components/properties/PropertyCard';
import { GridSkeleton } from '../components/ui/Skeletons';
import OfflineBanner from '../components/ui/OfflineBanner';
import { PHOTOS } from '../lib/assets';

const PAGE_SIZE = 12;
const BEDS = [1, 2, 3, 4, 5];
const PRICE_STEPS = [250000, 500000, 750000, 1000000, 1500000, 2500000, 5000000];
const RENT_STEPS = [1500, 2500, 3500, 5000, 7500, 10000, 15000];
const fmt = (n: number) => `$${n >= 1_000_000 ? `${n / 1_000_000}M` : `${n / 1000}k`}`;

export default function PropertiesPage() {
  const [sp, setSp] = useSearchParams();

  const filters = useMemo<PropertyFilters>(() => {
    const num = (k: string) => (sp.get(k) && Number.isFinite(Number(sp.get(k))) ? Number(sp.get(k)) : undefined);
    const listing = sp.get('listing');
    return {
      q: sp.get('q') || undefined,
      propertyType: sp.get('type') || undefined,
      listingType: listing === 'sale' || listing === 'rent' ? (listing as ListingType) : undefined,
      page: Math.max(1, num('page') ?? 1),
      pageSize: PAGE_SIZE,
      minPrice: num('min'),
      maxPrice: num('max'),
      bedrooms: num('beds'),
    };
  }, [sp]);

  const { data, loading, error, isDemo, reload } = useProperties(filters);

  // Debounce typing so we don't hit the API on every keystroke.
  const [qText, setQText] = useState(sp.get('q') ?? '');
  const qDebounced = useDebouncedValue(qText, 350);
  useEffect(() => {
    if (qDebounced !== (sp.get('q') ?? '')) set('q', qDebounced);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [qDebounced]);

  const set = (k: string, v: string) => {
    const next = new URLSearchParams(sp);
    if (v) next.set(k, v);
    else next.delete(k);
    if (k === 'listing') { next.delete('min'); next.delete('max'); }
    if (k !== 'page') next.delete('page'); // any filter change returns to page 1
    setSp(next, { replace: true });
  };

  const items = data?.items ?? [];
  const active = [...sp.keys()].length > 0;
  const priceSteps = sp.get('listing') === 'rent' ? RENT_STEPS : PRICE_STEPS;
  const totalPages = data?.totalPages ?? 1;
  const page = filters.page ?? 1;
  const goPage = (n: number) => {
    set('page', n > 1 ? String(n) : '');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="properties-page">
      <section className="interior-banner collection-banner">
        <img src={PHOTOS.villa} alt="Contemporary villa and landscaped pool" />
        <div className="container-x"><p className="eyebrow">The Skyline collection</p><h1>Find a place<br />to <em>call your own.</em></h1><p>Explore the fictional Miami demo inventory.</p></div>
      </section>
      <div className="container-x properties-content">

      <form
        role="search"
        aria-label="Filter properties"
        onSubmit={(e) => e.preventDefault()}
        className="property-filters grid gap-3 sm:grid-cols-2 lg:grid-cols-7"
      >
        <label className="text-xs text-muted lg:col-span-2">
          Search
          <input
            className="field mt-1"
            type="search"
            placeholder="Neighbourhood or keyword"
            value={qText}
            onChange={(e) => setQText(e.target.value)}
          />
        </label>
        <label className="text-xs text-muted">
          Type
          <select className="field mt-1" value={sp.get('type') ?? ''} onChange={(e) => set('type', e.target.value)}>
            <option value="">Any</option>
            {PROPERTY_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs text-muted">
          Buy / Rent
          <select className="field mt-1" value={sp.get('listing') ?? ''} onChange={(e) => set('listing', e.target.value)}>
            <option value="">Any</option>
            <option value="sale">For sale</option>
            <option value="rent">For rent</option>
          </select>
        </label>
        <label className="text-xs text-muted">
          Min price
          <select className="field mt-1" value={sp.get('min') ?? ''} onChange={(e) => set('min', e.target.value)}>
            <option value="">No min</option>
            {priceSteps.map((p) => (
              <option key={p} value={p}>
                {fmt(p)}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs text-muted">
          Max price
          <select className="field mt-1" value={sp.get('max') ?? ''} onChange={(e) => set('max', e.target.value)}>
            <option value="">No max</option>
            {priceSteps.map((p) => (
              <option key={p} value={p}>
                {fmt(p)}
              </option>
            ))}
          </select>
        </label>
        <label className="text-xs text-muted">
          Bedrooms
          <select className="field mt-1" value={sp.get('beds') ?? ''} onChange={(e) => set('beds', e.target.value)}>
            <option value="">Any</option>
            {BEDS.map((b) => (
              <option key={b} value={b}>
                {b}+
              </option>
            ))}
          </select>
        </label>
      </form>

      <div className="mt-8 space-y-6" aria-live="polite">
        {error && (
          <OfflineBanner
            isDemo={isDemo}
            tone={error.kind === 'offline' ? 'offline' : 'error'}
            message={!isDemo && error.kind !== 'offline' ? error.message : undefined}
            onRetry={reload}
          />
        )}
        {loading && <GridSkeleton count={6} />}
        {!loading && items.length > 0 && (
          <>
            <p className="text-sm text-muted">
              {data?.total ?? items.length} {(data?.total ?? items.length) === 1 ? 'property' : 'properties'}
            </p>
            <div className="collection-grid">
              {items.map((p, i) => (
                <PropertyCard key={p.id} property={p} fallbackIndex={i} />
              ))}
            </div>
            {totalPages > 1 && (
              <nav aria-label="Pagination" className="flex items-center justify-center gap-4 pt-4">
                <button className="btn-ghost" disabled={page <= 1} onClick={() => goPage(page - 1)}>
                  <ChevronLeft className="h-4 w-4" aria-hidden /> Previous
                </button>
                <span className="text-sm text-muted">
                  Page {page} of {totalPages}
                </span>
                <button className="btn-ghost" disabled={page >= totalPages} onClick={() => goPage(page + 1)}>
                  Next <ChevronRight className="h-4 w-4" aria-hidden />
                </button>
              </nav>
            )}
          </>
        )}
        {!loading && !error && items.length === 0 && (
          <div className="rounded-3xl border border-dashed border-white/15 p-12 text-center">
            <SearchX className="mx-auto h-8 w-8 text-muted" aria-hidden />
            <p className="mt-4 font-semibold">No properties match these filters.</p>
            <p className="mt-1 text-sm text-muted">Try widening your budget or bedroom count.</p>
            {active && (
              <button
                className="btn-ghost mt-5"
                onClick={() => {
                  setQText('');
                  setSp({}, { replace: true });
                }}
              >
                Clear filters
              </button>
            )}
          </div>
        )}
      </div>
      </div>
    </div>
  );
}
