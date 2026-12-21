import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { useProperties } from '../../hooks/useProperties';
import PropertyCard from '../properties/PropertyCard';
import { GridSkeleton } from '../ui/Skeletons';
import OfflineBanner from '../ui/OfflineBanner';

const FEATURED = { isFeatured: true, pageSize: 3 } as const;
const LATEST = { pageSize: 3, sortBy: 'created_at', sortOrder: 'desc' } as const;

export default function FeaturedProperties() {
  // Featured listings first; if none are flagged featured, show the newest available ones.
  const [useLatest, setUseLatest] = useState(false);
  const { data, loading: fetching, error, isDemo, reload } = useProperties(useLatest ? LATEST : FEATURED);
  const emptyFeatured = !useLatest && !fetching && !error && (data?.items.length ?? 0) === 0;
  useEffect(() => {
    if (emptyFeatured) setUseLatest(true);
  }, [emptyFeatured]);
  const loading = fetching || emptyFeatured;
  const items = (data?.items ?? []).slice(0, 3);

  return (
    <section className="collection-section" aria-labelledby="featured-heading">
      <div className="container-x">
      <div className="section-heading">
        <div>
          <p className="eyebrow">The collection</p>
          <h2 id="featured-heading">
            Residences with <em>character.</em>
          </h2>
        </div>
        <Link to="/properties" className="editorial-link">
          Explore all properties <ArrowUpRight size={18} aria-hidden />
        </Link>
      </div>

      <div className="mt-10 space-y-6">
        {error && (
          <OfflineBanner
            isDemo={isDemo}
            tone={error.kind === 'offline' ? 'offline' : 'error'}
            message={!isDemo && error.kind !== 'offline' ? error.message : undefined}
            onRetry={reload}
          />
        )}
        {loading && <GridSkeleton />}
        {!loading && items.length > 0 && (
          <div className="collection-grid">
            {items.map((p, i) => (
              <PropertyCard key={p.id} property={p} fallbackIndex={i} />
            ))}
          </div>
        )}
        {!loading && !error && items.length === 0 && (
          <p className="text-muted">No properties are listed right now.</p>
        )}
      </div>
      </div>
    </section>
  );
}
