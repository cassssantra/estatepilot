import { RotateCw, TriangleAlert, WifiOff } from 'lucide-react';

interface Props {
  /** Isolated mock data is on screen (dev fallback). */
  isDemo?: boolean;
  message?: string;
  /** Show the warning icon instead of the offline icon (server/validation errors). */
  tone?: 'offline' | 'error';
  onRetry?: () => void;
}

export default function OfflineBanner({ isDemo, message, tone = 'offline', onRetry }: Props) {
  const Icon = tone === 'error' ? TriangleAlert : WifiOff;
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className="flex flex-wrap items-start gap-3 rounded-2xl border border-gold/30 bg-gold/10 px-4 py-3 text-sm text-warm"
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0 text-gold" aria-hidden />
      <p className="min-w-0 flex-1">
        {message ??
          (isDemo
            ? 'Backend unreachable — showing clearly labelled offline placeholders. These are not real listings, and booking and the AI concierge are unavailable until the API is online.'
            : 'The service is unreachable right now. Please try again shortly.')}
      </p>
      {onRetry && (
        <button onClick={onRetry} className="inline-flex items-center gap-1.5 text-xs font-semibold underline hover:text-gold">
          <RotateCw className="h-3 w-3" aria-hidden /> Try again
        </button>
      )}
    </div>
  );
}
