import { useEffect, useId, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { RotateCcw, SendHorizontal, Sparkles, WifiOff } from 'lucide-react';
import { useChat } from './ChatContext';
import type { ChatMessage, Slot } from '../../api/types';
import { appointmentStatusLabel, formatPrice, formatSlotDay, formatSlotTime, slotTzName, cx } from '../../lib/format';
import SmartImage from '../ui/SmartImage';
import { listingImage, propertyPhoto } from '../../lib/assets';
import BookingForm from '../booking/BookingForm';

const STARTERS = [
  "I'm looking for a 2-bedroom condo in Miami under $900,000",
  'Show me waterfront homes',
  'I want to book a visit',
];

function SlotChoices({
  slots,
  conversationId,
  leadId,
  propertyId,
}: {
  slots: Slot[];
  conversationId: string | null;
  leadId: string | null;
  propertyId: string | null;
}) {
  const [dropped, setDropped] = useState<Set<string>>(new Set());
  const visible = slots.filter((s) => !dropped.has(s.start));
  const [chosen, setChosen] = useState<Slot | null>(null);
  if (chosen) {
    return (
      <div className="mt-3 rounded-2xl border border-white/10 bg-midnight/60 p-4">
        <BookingForm
          slot={chosen}
          propertyId={propertyId}
          conversationId={conversationId}
          leadId={leadId}
          onCancel={() => setChosen(null)}
          onConflict={() => {
            // That slot was just taken: hide it and let the visitor pick another offered time.
            setDropped((d) => new Set(d).add(chosen.start));
            setChosen(null);
          }}
        />
      </div>
    );
  }
  return (
    <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Available visit times from our booking system">
      {visible.length === 0 && (
        <p className="text-xs text-muted">Those times are no longer available — ask me for fresh ones.</p>
      )}
      {visible.map((s) => (
        <button
          key={s.start}
          title={s.displayLabel}
          onClick={() => setChosen(s)}
          className="rounded-full border border-white/15 px-3 py-1.5 text-xs transition hover:border-electric hover:bg-electric/10"
        >
          {formatSlotDay(s.start, s.timezone)} · {formatSlotTime(s.start, s.timezone)}
        </button>
      ))}
    </div>
  );
}

function Bubble({ m, conversationId, onRetry }: { m: ChatMessage; conversationId: string | null; onRetry: () => void }) {
  const mine = m.role === 'user';
  if (m.error) {
    return (
      <div role="alert" className="flex items-start gap-2 rounded-2xl border border-red-400/30 bg-red-500/10 p-3 text-sm text-red-100">
        <WifiOff className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
        <div className="space-y-2">
          <p>{m.content}</p>
          <button onClick={onRetry} className="inline-flex items-center gap-1.5 text-xs font-semibold underline">
            <RotateCcw className="h-3 w-3" aria-hidden /> Retry
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className={cx('flex', mine ? 'justify-end' : 'justify-start')}>
      <div
        className={cx(
          'max-w-[88%] rounded-2xl px-4 py-3 text-sm leading-relaxed',
          mine ? 'chat-bubble-user' : 'chat-bubble-ai',
        )}
      >
        <p className="whitespace-pre-wrap">{m.content}</p>

        {m.recommendations && m.recommendations.length > 0 && (
          <ul className="mt-3 space-y-3">
            {m.recommendations.map((p) => (
              <li key={p.id}>
                <Link
                  to={`/properties/${encodeURIComponent(p.id)}`}
                  className="flex gap-3 overflow-hidden rounded-xl border border-white/10 bg-midnight/60 p-2 transition hover:border-white/30"
                >
                  <div className="h-16 w-20 shrink-0 overflow-hidden rounded-lg">
                    <SmartImage
                      src={listingImage(p.images[0])}
                      fallback={propertyPhoto(p)}
                      alt={p.isDemo ? 'Illustrative residence' : p.title}
                    />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">{p.title}</p>
                    {p.isDemo && <p className="text-[10px] text-muted">Illustrative photo</p>}
                    <p className="text-sm font-bold text-gold">{formatPrice(p.price, p.listingType)}</p>
                    <p className="truncate text-xs text-muted">
                      {[p.bedrooms != null && `${p.bedrooms} bd`, p.bathrooms != null && `${p.bathrooms} ba`, p.areaSqft != null && `${p.areaSqft.toLocaleString()} sqft`]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        )}

        {m.slots && m.slots.length > 0 && (
          <SlotChoices
            slots={m.slots}
            conversationId={conversationId}
            leadId={m.leadId ?? null}
            // Only attach a property when the reply recommended exactly one.
            propertyId={m.recommendations?.length === 1 ? m.recommendations[0].id : null}
          />
        )}

        {m.appointment && (
          <p className="mt-3 rounded-xl bg-cyan-soft/10 p-3 text-xs text-cyan-soft">
            Booking recorded by our system: {formatSlotDay(m.appointment.start)} at{' '}
            {formatSlotTime(m.appointment.start)} {slotTzName(m.appointment.start)} ({appointmentStatusLabel(m.appointment.status)}).
          </p>
        )}
      </div>
    </div>
  );
}

export default function ChatWindow({ className }: { className?: string }) {
  const { messages, sending, send, retryLast, conversationId, reset } = useChat();
  const [text, setText] = useState('');
  const inputId = useId();
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const scroller = endRef.current?.parentElement;
    if (scroller) scroller.scrollTop = scroller.scrollHeight;
  }, [messages, sending]);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (!text.trim() || sending) return;
    const t = text;
    setText('');
    void send(t);
  }

  return (
    <div className={cx('chat-window flex min-h-0 flex-col', className)}>
      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto px-4 py-4" aria-live="polite" aria-busy={sending}>
        {messages.length === 0 && (
          <div className="space-y-4 py-6 text-center">
            <div className="concierge-orb chat-orb"><Sparkles size={28} aria-hidden /></div>
            <h3 className="chat-welcome">How can we help you find home?</h3>
            <p className="text-sm text-muted">
              Tell me what you are looking for. Property suggestions and visit times come straight from the
              Skyline Realty demo system.
            </p>
            <div className="flex flex-col items-stretch gap-2">
              {STARTERS.map((s) => (
                <button
                  key={s}
                  onClick={() => void send(s)}
                  disabled={sending}
                  className="chat-starter"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}
        {messages.map((m) => (
          <Bubble key={m.id} m={m} conversationId={conversationId} onRetry={() => void retryLast()} />
        ))}
        {sending && (
          <div className="flex" role="status" aria-label="Concierge is typing">
            <div className="flex gap-1 rounded-2xl bg-slate px-4 py-3">
              {[0, 1, 2].map((i) => (
                <span
                  key={i}
                  className="h-2 w-2 animate-pulse rounded-full bg-muted"
                  style={{ animationDelay: `${i * 160}ms` }}
                />
              ))}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={submit} className="border-t border-white/10 p-3">
        <div className="flex items-center gap-2">
          <label htmlFor={inputId} className="sr-only">
            Message the concierge
          </label>
          <input
            id={inputId}
            className="field"
            placeholder="Describe your ideal home…"
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={1000}
            autoComplete="off"
          />
          <button className="btn-primary !px-4" type="submit" disabled={sending || !text.trim()} aria-label="Send message">
            <SendHorizontal className="h-4 w-4" aria-hidden />
          </button>
        </div>
        <div className="mt-2 flex items-center justify-between text-[11px] text-muted">
          <span>AI assistant · demo data only, not real listings.</span>
          {messages.length > 0 && (
            <button type="button" disabled={sending} onClick={reset} className="underline hover:text-warm">
              New conversation
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
