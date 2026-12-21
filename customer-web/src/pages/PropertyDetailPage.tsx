import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Bath, BedDouble, MapPin, Maximize2 } from 'lucide-react';
import { useProperty } from '../hooks/useProperties';
import { formatPrice, propertyTypeLabel, statusLabel } from '../lib/format';
import { listingImage, propertyPhoto } from '../lib/assets';
import SmartImage from '../components/ui/SmartImage';
import OfflineBanner from '../components/ui/OfflineBanner';
import { DetailSkeleton } from '../components/ui/Skeletons';
import BookingFlow from '../components/booking/BookingFlow';
import { useChat } from '../components/chat/ChatContext';

export default function PropertyDetailPage() {
  const { id } = useParams();
  const { data: p, loading, error, isDemo, reload } = useProperty(id);
  const { conversationId, leadId } = useChat();

  if (loading) return <DetailSkeleton />;

  if (!p) {
    return (
      <div className="container-x pb-24 pt-32">
        <Link to="/properties" className="inline-flex items-center gap-2 text-sm text-muted hover:text-warm">
          <ArrowLeft className="h-4 w-4" aria-hidden /> All properties
        </Link>
        <div className="mt-8">
          <OfflineBanner
            tone={error?.kind === 'offline' ? 'offline' : 'error'}
            // An invalid / unknown id is a 404 (or 422 for a malformed UUID): both mean "not found" to a visitor.
            message={
              error?.kind === 'not_found' || error?.kind === 'validation'
                ? 'This property could not be found. It may have been removed.'
                : error?.kind === 'offline'
                  ? undefined
                  : error?.message
            }
            onRetry={error?.kind === 'not_found' || error?.kind === 'validation' ? undefined : reload}
          />
        </div>
      </div>
    );
  }

  const realImages = p.images.filter(src => Boolean(listingImage(src)));
  const gallery = realImages.length > 0 ? realImages.slice(0, 3) : p.isDemo ? ['', '', ''] : [''];

  return (
    <div className="container-x detail-page pb-24 pt-28">
      <Link to="/properties" className="inline-flex items-center gap-2 text-sm text-muted hover:text-warm">
        <ArrowLeft className="h-4 w-4" aria-hidden /> All properties
      </Link>

      {isDemo && (
        <div className="mt-4">
          <OfflineBanner isDemo />
        </div>
      )}

      <div className={`detail-gallery mt-6 ${gallery.length > 1 ? 'detail-gallery-multi' : ''}`}>
        {gallery.slice(0, 3).map((src, i) => (
          <div
            key={src || i}
            className="detail-photo"
          >
            <SmartImage src={src || undefined} fallback={propertyPhoto(p, i)} alt={p.isDemo ? `Illustrative residence photo ${i + 1}` : `${p.title} — photo ${i + 1}`} eager={i === 0} />
          </div>
        ))}
      </div>

      {p.isDemo && <p className="mt-3 text-xs text-muted">Illustrative stock photography · not photographs of the actual fictional residence.</p>}
      <div className="mt-10 grid gap-10 lg:grid-cols-[1fr_380px]">
        <div>
          <p className="eyebrow">
            {propertyTypeLabel(p.propertyType)} · {p.listingType === 'rent' ? 'For rent' : 'For sale'}
          </p>
          <h1 className="detail-title mt-3">{p.title}</h1>
          <p className="mt-4 text-3xl font-bold text-gold">{formatPrice(p.price, p.listingType)}</p>
          <p className="mt-3 flex items-center gap-2 text-muted">
            <MapPin className="h-4 w-4" aria-hidden />
            {[p.address, p.locality, p.city].filter(Boolean).join(', ')}{' '}
            {p.isDemo && <span className="text-xs">(demo address)</span>}
          </p>

          <dl className="detail-specs mt-8 grid grid-cols-3 gap-4 p-5">
            <div>
              <dt className="flex items-center gap-1.5 text-xs text-muted"><BedDouble className="h-4 w-4" aria-hidden /> Bedrooms</dt>
              <dd className="mt-1 text-xl font-semibold">{p.bedrooms ?? '—'}</dd>
            </div>
            <div>
              <dt className="flex items-center gap-1.5 text-xs text-muted"><Bath className="h-4 w-4" aria-hidden /> Bathrooms</dt>
              <dd className="mt-1 text-xl font-semibold">{p.bathrooms ?? '—'}</dd>
            </div>
            <div>
              <dt className="flex items-center gap-1.5 text-xs text-muted"><Maximize2 className="h-4 w-4" aria-hidden /> Area</dt>
              <dd className="mt-1 text-xl font-semibold">{p.areaSqft != null ? `${p.areaSqft.toLocaleString()} sqft` : '—'}</dd>
            </div>
          </dl>

          {p.description && (
            <div className="mt-8">
              <h2 className="text-lg font-semibold">About this property</h2>
              <p className="mt-3 whitespace-pre-line leading-relaxed text-muted">{p.description}</p>
            </div>
          )}
          {p.amenities.length > 0 && (
            <div className="mt-8">
              <h2 className="text-lg font-semibold">Amenities</h2>
              <ul className="mt-3 flex flex-wrap gap-2">
                {p.amenities.map((a) => (
                  <li key={a} className="rounded-full border border-white/10 px-3 py-1 text-sm text-muted">
                    {a}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p className="mt-8 text-xs text-muted">
            Status: {statusLabel(p.status)}.{' '}
            {p.demoDisclaimer || (p.isDemo ? 'Demo data — not a verified live listing.' : '')}
          </p>
        </div>

        <aside className="lg:sticky lg:top-24 lg:self-start">
          {isDemo ? (
            <OfflineBanner message="Booking is unavailable in offline demo mode." />
          ) : p.status === 'sold' || p.status === 'rented' || p.status === 'off_market' ? (
            <div className="rounded-3xl border border-white/10 bg-deep p-6 text-sm text-muted">
              <p className="font-semibold text-warm">Viewings are closed for this property.</p>
              <p className="mt-2">It is currently marked “{statusLabel(p.status)}”. Browse other residences instead.</p>
            </div>
          ) : (
            <BookingFlow propertyId={p.id} conversationId={conversationId} leadId={leadId} />
          )}
        </aside>
      </div>
    </div>
  );
}
