import { Link } from 'react-router-dom';
import { Bath, BedDouble, Maximize2, MapPin } from 'lucide-react';
import type { Property } from '../../api/types';
import { formatPrice, statusLabel } from '../../lib/format';
import { ASSETS } from '../../lib/assets';
import SmartImage from '../ui/SmartImage';

interface Props {
  property: Property;
  compact?: boolean;
  fallbackIndex?: number;
}

export default function PropertyCard({ property: p, compact, fallbackIndex = 0 }: Props) {
  const fb = ASSETS.featured[fallbackIndex % ASSETS.featured.length].placeholder;
  return (
    <article className="group overflow-hidden rounded-3xl border border-white/10 bg-deep transition hover:border-white/25 hover:shadow-lift">
      <Link to={`/properties/${encodeURIComponent(p.id)}`} className="block" aria-label={`View ${p.title}`}>
        <div className={compact ? 'aspect-[16/10] overflow-hidden' : 'aspect-[4/3] overflow-hidden'}>
          <SmartImage
            src={p.images[0]}
            fallback={fb}
            alt={p.title}
            className="transition duration-700 group-hover:scale-[1.04]"
          />
        </div>
        <div className="space-y-3 p-5">
          <div className="flex items-start justify-between gap-3">
            <h3 className="text-base font-semibold leading-snug">{p.title}</h3>
            {p.status !== 'available' && (
              <span className="shrink-0 rounded-full bg-gold/15 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-gold">
                {statusLabel(p.status)}
              </span>
            )}
          </div>
          <p className="text-xl font-bold text-gold">{formatPrice(p.price, p.listingType)}</p>
          <p className="flex items-center gap-1.5 text-sm text-muted">
            <MapPin className="h-3.5 w-3.5" aria-hidden />
            {[p.locality, p.city].filter(Boolean).join(', ')}
          </p>
          <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-muted">
            {p.bedrooms != null && (
              <li className="flex items-center gap-1.5">
                <BedDouble className="h-4 w-4" aria-hidden /> {p.bedrooms} bd
              </li>
            )}
            {p.bathrooms != null && (
              <li className="flex items-center gap-1.5">
                <Bath className="h-4 w-4" aria-hidden /> {p.bathrooms} ba
              </li>
            )}
            {p.areaSqft != null && (
              <li className="flex items-center gap-1.5">
                <Maximize2 className="h-4 w-4" aria-hidden /> {p.areaSqft.toLocaleString()} sqft
              </li>
            )}
          </ul>
        </div>
      </Link>
    </article>
  );
}
