import { useEffect, useState } from 'react';
import { Building2 } from 'lucide-react';
import { api } from '../api/endpoints';
import type { Message } from '../api/types';
import { dateTime } from '../lib/format';

/** Titles of the properties the assistant recommended in a message (ids resolved via the properties API). */
function Recommended({ ids }: { ids: string[] }) {
  const [titles, setTitles] = useState<(string | null)[] | null>(null);
  const key = ids.join(',');
  useEffect(() => {
    let live = true;
    Promise.all(ids.map((id) => api.propertyTitle(id))).then((t) => live && setTitles(t));
    return () => {
      live = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return (
    <ul className="mt-2 flex flex-wrap gap-1.5" aria-label="Recommended properties">
      {ids.map((id, i) => (
        <li key={id} className="inline-flex items-center gap-1 rounded-md border border-gold/40 px-2 py-0.5 text-xs text-gold">
          <Building2 className="h-3 w-3" aria-hidden /> {titles ? (titles[i] ?? 'Property unavailable') : 'Loading…'}
        </li>
      ))}
    </ul>
  );
}

export function MessageTimeline({ messages }: { messages: Message[] }) {
  if (messages.length === 0) return <p className="p-6 text-center text-sm text-muted">No messages recorded.</p>;
  return (
    <ol className="space-y-3" aria-label="Message timeline">
      {messages.map((m) => {
        const visitor = m.role === 'user';
        return (
          <li key={m.id} className={`flex ${visitor ? 'justify-start' : 'justify-end'}`}>
            <div className={`max-w-[85%] rounded-xl border px-3.5 py-2.5 ${visitor ? 'border-slate-600 bg-slate' : 'border-electric/40 bg-electric/10'}`}>
              <p className="mb-1 text-[11px] font-bold uppercase tracking-wide text-muted">
                {visitor ? 'Visitor' : m.role === 'assistant' ? 'AI assistant' : m.role}
                <span className="ml-2 font-normal normal-case">{dateTime(m.timestamp)}</span>
              </p>
              {/* Rendered as plain text (React escapes it): message content is untrusted visitor/LLM input. */}
              <p className="whitespace-pre-wrap break-words text-sm">{m.content}</p>
              {m.recommendedPropertyIds.length > 0 && <Recommended ids={m.recommendedPropertyIds} />}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

export function ExtractedSummary({ fields }: { fields: Record<string, string> }) {
  const entries = Object.entries(fields);
  if (entries.length === 0) return <p className="text-sm text-muted">No qualification fields extracted yet.</p>;
  return (
    <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
      {entries.map(([k, v]) => (
        <div key={k}>
          <dt className="text-xs font-semibold uppercase tracking-wide text-muted">{k}</dt>
          <dd className="break-words capitalize-first">{v}</dd>
        </div>
      ))}
    </dl>
  );
}
