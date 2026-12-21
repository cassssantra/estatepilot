import { Link } from 'react-router-dom';
import { ArrowUpRight, Bath, BedDouble, Maximize2, MapPin } from 'lucide-react';
import type { PointerEvent } from 'react';
import type { Property } from '../../api/types';
import { formatPrice, propertyTypeLabel, statusLabel } from '../../lib/format';
import { listingImage, propertyPhoto } from '../../lib/assets';
import SmartImage from '../ui/SmartImage';

interface Props {
  property: Property;
  compact?: boolean;
  fallbackIndex?: number;
}

export default function PropertyCard({ property: p, compact, fallbackIndex = 0 }: Props) {
  function tilt(e: PointerEvent<HTMLElement>) {
    if (e.pointerType !== 'mouse' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty('--rx', `${(0.5 - (e.clientY-r.top)/r.height)*5}deg`);
    e.currentTarget.style.setProperty('--ry', `${((e.clientX-r.left)/r.width-0.5)*5}deg`);
  }
  function reset(e: PointerEvent<HTMLElement>) {
    e.currentTarget.style.setProperty('--rx', '0deg');
    e.currentTarget.style.setProperty('--ry', '0deg');
  }
  return (
    <article className="residence-card" onPointerMove={tilt} onPointerLeave={reset}>
      <Link to={`/properties/${encodeURIComponent(p.id)}`} aria-label={`View ${p.title}`} className="residence-link">
        <div className={`residence-image ${compact ? 'residence-image-compact' : ''}`}>
          <SmartImage src={listingImage(p.images[0])} fallback={propertyPhoto(p)} eager={fallbackIndex < 3} alt={p.isDemo ? 'Illustrative residential architecture' : p.title} />
          <span className="residence-type">{p.listingType === 'rent' ? 'For rent' : 'For sale'}</span>
          {p.status !== 'available' && <span className="residence-status">{statusLabel(p.status)}</span>}
          {p.isDemo && <span className="image-note">Illustrative photo</span>}
          <span className="residence-arrow" aria-hidden><ArrowUpRight size={22}/></span>
        </div>
        <div className="residence-body">
          <div className="residence-location"><MapPin size={13} aria-hidden />{[p.locality, p.city].filter(Boolean).join(', ') || propertyTypeLabel(p.propertyType)}</div>
          <h3>{p.title}</h3>
          <p className="residence-price">{formatPrice(p.price, p.listingType)}</p>
          <ul className="residence-specs">
            {p.bedrooms != null && <li><BedDouble size={16} aria-hidden /> {p.bedrooms} beds</li>}
            {p.bathrooms != null && <li><Bath size={16} aria-hidden /> {p.bathrooms} baths</li>}
            {p.areaSqft != null && <li><Maximize2 size={15} aria-hidden /> {p.areaSqft.toLocaleString()} sqft</li>}
          </ul>
        </div>
      </Link>
    </article>
  );
}
