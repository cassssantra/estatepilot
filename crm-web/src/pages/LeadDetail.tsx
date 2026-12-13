import { useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Save } from 'lucide-react';
import { api } from '../api/endpoints';
import { errorMessage } from '../api/client';
import { LEAD_INTENTS, LEAD_STATUSES, LEAD_TIMELINES, PROPERTY_TYPES, timelineLabel } from '../api/contract';
import type { Lead, LeadIntent, LeadPatch } from '../api/types';
import { useAsync } from '../lib/useAsync';
import { changed } from '../lib/derive';
import { CategoryBadge, ConsentBadge, ErrorState, Field, Loading, PageHeader, ScoreBar, StatusBadge } from '../components/ui';
import { MessageTimeline } from '../components/Timeline';
import { useToast } from '../components/Toast';
import { budget, dateTime, orDash, titleCase } from '../lib/format';

interface Form {
  name: string;
  email: string;
  phone: string;
  intent: LeadIntent;
  status: string;
  budgetMin: string;
  budgetMax: string;
  preferredLocation: string;
  propertyType: string;
  bedrooms: string;
  timeline: string;
  requirements: string;
  notes: string;
}

const toForm = (l: Lead): Form => ({
  name: l.name ?? '',
  email: l.email ?? '',
  phone: l.phone ?? '',
  intent: l.intent,
  status: l.status,
  budgetMin: l.budgetMin?.toString() ?? '',
  budgetMax: l.budgetMax?.toString() ?? '',
  preferredLocation: l.preferredLocation ?? '',
  propertyType: l.propertyType ?? '',
  bedrooms: l.bedrooms?.toString() ?? '',
  timeline: l.timeline ?? '',
  requirements: l.requirements.join('\n'),
  notes: l.notes ?? '',
});

const numOrNull = (s: string) => (s.trim() === '' ? null : Number(s));
const textOrNull = (s: string) => (s.trim() === '' ? null : s.trim());
const lines = (s: string) => s.split('\n').map((x) => x.trim()).filter(Boolean);

/** The editable slice of a lead, in the shape PATCH expects. */
const toPatch = (f: Form, consent: boolean): Required<LeadPatch> => ({
  name: textOrNull(f.name),
  email: textOrNull(f.email),
  phone: textOrNull(f.phone),
  intent: f.intent,
  status: f.status,
  budgetMin: numOrNull(f.budgetMin),
  budgetMax: numOrNull(f.budgetMax),
  preferredLocation: textOrNull(f.preferredLocation),
  propertyType: textOrNull(f.propertyType),
  bedrooms: numOrNull(f.bedrooms),
  timeline: textOrNull(f.timeline),
  requirements: lines(f.requirements),
  notes: textOrNull(f.notes),
  followUpConsent: consent,
});

function validate(f: Form): Partial<Record<keyof Form, string>> {
  const e: Partial<Record<keyof Form, string>> = {};
  for (const k of ['budgetMin', 'budgetMax', 'bedrooms'] as const) {
    if (f[k].trim() !== '' && (!Number.isFinite(Number(f[k])) || Number(f[k]) < 0)) e[k] = 'Enter a non-negative number.';
  }
  if (!e.budgetMin && !e.budgetMax && f.budgetMin && f.budgetMax && Number(f.budgetMin) > Number(f.budgetMax)) {
    e.budgetMax = 'Maximum must be at least the minimum.';
  }
  if (f.bedrooms && !e.bedrooms && !Number.isInteger(Number(f.bedrooms))) e.bedrooms = 'Whole number required.';
  if (f.email.trim() && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email.trim())) e.email = 'Enter a valid email address.';
  return e;
}

/** Keeps a value the backend sent selectable even if it is outside the published enum. */
const withCurrent = (options: readonly string[], current: string) => (current && !options.includes(current) ? [...options, current] : [...options]);

export default function LeadDetail() {
  const { leadId = '' } = useParams();
  const toast = useToast();
  const detail = useAsync(() => api.lead(leadId), [leadId]);
  // The detail response lists conversation summaries; full message timelines come from each conversation.
  const summaries = detail.data?.conversations;
  const convs = useAsync(
    async () => Promise.all((summaries ?? []).map((c) => (c.messages.length ? Promise.resolve(c) : api.conversation(c.id)))),
    [summaries],
  );

  const [form, setForm] = useState<Form | null>(null);
  const [consent, setConsent] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<keyof Form, string>>>({});
  const [saving, setSaving] = useState(false);
  const [current, setCurrent] = useState<Lead | null>(null);

  useEffect(() => {
    if (detail.data) {
      setCurrent(detail.data.lead);
      setForm(toForm(detail.data.lead));
      setConsent(detail.data.lead.followUpConsent);
    }
  }, [detail.data]);

  if (detail.loading && !current) return <Loading label="Loading lead…" />;
  if (detail.error) return <ErrorState message={detail.error} onRetry={detail.reload} />;
  if (!current || !form) return null;

  const set = <K extends keyof Form>(k: K, v: Form[K]) => setForm({ ...form, [k]: v });
  const patch = changed(toPatch(toForm(current), current.followUpConsent), toPatch(form, consent));
  const dirty = Object.keys(patch).length > 0;

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const errs = validate(form);
    setErrors(errs);
    if (Object.keys(errs).length || !dirty) return;
    setSaving(true);
    try {
      // Only changed fields are sent; the backend recomputes score, breakdown and category.
      const updated = await api.updateLead(current.id, patch);
      setCurrent(updated);
      setForm(toForm(updated));
      setConsent(updated.followUpConsent);
      toast('success', `Lead saved. Score is now ${updated.score} (${updated.category}).`);
    } catch (err) {
      toast('error', `Could not save lead: ${errorMessage(err)}`);
    } finally {
      setSaving(false);
    }
  };

  const bind = (k: keyof Form) => ({
    id: `lf-${k}`,
    className: 'input',
    value: form[k],
    'aria-invalid': !!errors[k],
    'aria-describedby': errors[k] ? `lf-${k}-err` : undefined,
    onChange: (ev: { target: { value: string } }) => set(k, ev.target.value as never),
  });

  const breakdown = Object.entries(current.scoreBreakdown);
  const appointments = detail.data?.appointments ?? [];

  return (
    <>
      <Link to="/leads" className="mb-4 inline-flex items-center gap-1 text-sm text-muted hover:text-warm">
        <ArrowLeft className="h-4 w-4" /> Back to leads
      </Link>
      <PageHeader title={current.name ?? 'Anonymous visitor'} subtitle={`Lead ${current.id}${current.source ? ` · source: ${titleCase(current.source)}` : ''}`} />

      <div className="grid gap-4 lg:grid-cols-3">
        <section className="card p-5 lg:col-span-1" aria-label="Summary">
          <div className="flex flex-wrap items-center gap-2">
            <CategoryBadge category={current.category} />
            <ConsentBadge consent={current.followUpConsent} />
            <StatusBadge status={current.status} />
          </div>
          <div className="mt-4"><ScoreBar score={current.score} /></div>
          {breakdown.length > 0 && (
            <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-1 text-xs" aria-label="Score breakdown">
              {breakdown.map(([k, v]) => (
                <div key={k} className="flex justify-between gap-2">
                  <dt className="text-muted">{titleCase(k)}</dt>
                  <dd className="font-semibold tabular-nums">{v}</dd>
                </div>
              ))}
            </dl>
          )}
          <p className="mt-3 text-xs text-muted">
            Score, breakdown and temperature are recomputed by the backend whenever the lead is saved and are read-only here.
          </p>
          <dl className="mt-5 space-y-3 text-sm">
            <div>
              <dt className="label">Contact</dt>
              <dd>
                {current.email || current.phone ? (
                  <>
                    {orDash(current.email)}
                    <br />
                    {orDash(current.phone)}
                    {!current.followUpConsent && <span className="mt-1 block text-xs text-gold">Contact details on file, but the visitor has NOT given follow-up permission. Do not contact.</span>}
                  </>
                ) : (
                  'Not provided'
                )}
              </dd>
            </div>
            <div><dt className="label">Budget</dt><dd>{budget(current.budgetMin, current.budgetMax)}</dd></div>
            <div><dt className="label">Created</dt><dd>{dateTime(current.createdAt)}</dd></div>
            <div><dt className="label">Updated</dt><dd>{dateTime(current.updatedAt)}</dd></div>
          </dl>
        </section>

        <form className="card p-5 lg:col-span-2" onSubmit={onSubmit} noValidate aria-label="Edit qualification">
          <h2 className="mb-4 text-sm font-bold">Qualification</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Name" htmlFor="lf-name" error={errors.name}><input {...bind('name')} autoComplete="off" /></Field>
            <Field label="Status" htmlFor="lf-status">
              <select {...bind('status')}>
                {withCurrent(LEAD_STATUSES, form.status).map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
              </select>
            </Field>
            <Field label="Email" htmlFor="lf-email" error={errors.email}><input {...bind('email')} type="email" autoComplete="off" /></Field>
            <Field label="Phone" htmlFor="lf-phone"><input {...bind('phone')} type="tel" autoComplete="off" /></Field>
            <Field label="Intent" htmlFor="lf-intent">
              <select {...bind('intent')}>
                {LEAD_INTENTS.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
              </select>
            </Field>
            <Field label="Timeline" htmlFor="lf-timeline">
              <select {...bind('timeline')}>
                <option value="">Not specified</option>
                {withCurrent(LEAD_TIMELINES, form.timeline).map((s) => <option key={s} value={s}>{timelineLabel(s)}</option>)}
              </select>
            </Field>
            <Field label="Budget min (USD)" htmlFor="lf-budgetMin" error={errors.budgetMin}><input {...bind('budgetMin')} inputMode="numeric" /></Field>
            <Field label="Budget max (USD)" htmlFor="lf-budgetMax" error={errors.budgetMax}><input {...bind('budgetMax')} inputMode="numeric" /></Field>
            <Field label="Preferred location" htmlFor="lf-preferredLocation"><input {...bind('preferredLocation')} /></Field>
            <Field label="Property type" htmlFor="lf-propertyType">
              <select {...bind('propertyType')}>
                <option value="">Not specified</option>
                {withCurrent(PROPERTY_TYPES, form.propertyType).map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
              </select>
            </Field>
            <Field label="Bedrooms" htmlFor="lf-bedrooms" error={errors.bedrooms}><input {...bind('bedrooms')} inputMode="numeric" /></Field>
            <div className="flex items-end">
              <label className="flex items-start gap-2 text-sm">
                <input type="checkbox" className="mt-1 h-4 w-4 accent-[#438BFF]" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
                <span>
                  Follow-up consent
                  <span className="block text-xs text-muted">Tick only if the visitor explicitly agreed to be contacted. Having an email or phone number is not consent.</span>
                </span>
              </label>
            </div>
            <div className="sm:col-span-2">
              <Field label="Requirements (one per line)" htmlFor="lf-requirements"><textarea {...bind('requirements')} rows={3} /></Field>
            </div>
            <div className="sm:col-span-2">
              <Field label="Internal notes" htmlFor="lf-notes"><textarea {...bind('notes')} rows={3} /></Field>
            </div>
          </div>
          <div className="mt-5 flex items-center justify-between gap-3">
            <p className="text-xs text-muted">Changes are saved only after the backend confirms them. Score may change after saving.</p>
            <button type="submit" className="btn-primary shrink-0 whitespace-nowrap" disabled={saving || !dirty}>
              <Save className="h-4 w-4" /> {saving ? 'Saving…' : 'Save changes'}
            </button>
          </div>
        </form>
      </div>

      <section className="card mt-4" aria-label="Appointments">
        <div className="flex items-center justify-between p-5 pb-2">
          <h2 className="text-sm font-bold">Appointments</h2>
          <Link to="/appointments" className="text-xs text-electric hover:underline">Manage appointments</Link>
        </div>
        {appointments.length === 0 ? (
          <p className="p-6 text-center text-sm text-muted">No viewings booked for this lead.</p>
        ) : (
          <ul className="divide-y divide-slate-600/50">
            {appointments.map((a) => (
              <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3 text-sm">
                <div>
                  <p className="font-semibold">{dateTime(a.start)}</p>
                  <p className="text-xs text-muted">{a.propertyTitle ?? (a.propertyId ? 'Property unavailable' : 'No property selected')}</p>
                </div>
                <StatusBadge status={a.status} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card mt-4 p-5" aria-label="Conversation history">
        <h2 className="mb-4 text-sm font-bold">Conversation history</h2>
        {convs.loading && !convs.data ? (
          <Loading />
        ) : convs.error ? (
          <ErrorState message={convs.error} onRetry={convs.reload} />
        ) : !convs.data || convs.data.length === 0 ? (
          <p className="p-6 text-center text-sm text-muted">No conversations linked to this lead.</p>
        ) : (
          <div className="space-y-8">
            {convs.data.map((c) => (
              <div key={c.id}>
                <p className="mb-3 text-xs text-muted">
                  <Link to={`/conversations/${c.id}`} className="text-electric hover:underline">{c.title ?? `Conversation ${c.id.slice(0, 8)}`}</Link> · started {dateTime(c.createdAt)}
                </p>
                <MessageTimeline messages={c.messages} />
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
