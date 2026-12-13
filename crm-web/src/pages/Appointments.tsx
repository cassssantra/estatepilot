import { useMemo, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { Pencil, Trash2 } from 'lucide-react';
import { api } from '../api/endpoints';
import { errorCode, errorMessage } from '../api/client';
import { APPOINTMENT_STATUSES, MAX_PAGE_SIZE } from '../api/contract';
import type { Appointment, AppointmentPatch, Slot } from '../api/types';
import { useAsync } from '../lib/useAsync';
import { changed } from '../lib/derive';
import { AsyncBoundary, ErrorState, Field, Loading, Modal, PageHeader, StatusBadge } from '../components/ui';
import { useToast } from '../components/Toast';
import { dateTime, isUpcoming, orDash, titleCase } from '../lib/format';

const STATUSES: string[] = [...APPOINTMENT_STATUSES];
const day = (offsetDays = 0) => new Date(Date.now() + offsetDays * 86400000).toISOString().slice(0, 10);
const time = (iso: string | null) => (iso ? new Date(iso).getTime() : 0);
const textOrNull = (s: string) => (s.trim() === '' ? null : s.trim());

/** Edit visitor details / notes and, optionally, move the booking to a free slot. */
function AppointmentEditor({ appt, onClose, onSaved }: { appt: Appointment; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [f, setF] = useState({
    visitorName: appt.visitorName ?? '',
    visitorEmail: appt.visitorEmail ?? '',
    visitorPhone: appt.visitorPhone ?? '',
    notes: appt.notes ?? '',
  });
  const [date, setDate] = useState('');
  const [slot, setSlot] = useState<Slot | null>(null);
  const [emailError, setEmailError] = useState<string | undefined>();
  const [saving, setSaving] = useState(false);
  // Free slots come from the customer API; the backend re-checks overlap when the PATCH is sent.
  const slots = useAsync(() => (date ? api.availableSlots({ date, propertyId: appt.propertyId }) : Promise.resolve(null)), [date]);
  const free = slots.data?.slots.filter((s) => s.available) ?? [];

  const bind = (k: keyof typeof f) => ({
    id: `af-${k}`,
    className: 'input',
    value: f[k],
    onChange: (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value }),
  });

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (f.visitorEmail.trim() && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.visitorEmail.trim())) {
      setEmailError('Enter a valid email address.');
      return;
    }
    setEmailError(undefined);
    const before = { visitorName: appt.visitorName, visitorEmail: appt.visitorEmail, visitorPhone: appt.visitorPhone, notes: appt.notes };
    const after = { visitorName: textOrNull(f.visitorName), visitorEmail: textOrNull(f.visitorEmail), visitorPhone: textOrNull(f.visitorPhone), notes: textOrNull(f.notes) };
    const patch: AppointmentPatch = { ...changed(before, after), ...(slot ? { start: slot.start, end: slot.end } : {}) };
    if (Object.keys(patch).length === 0) {
      onClose();
      return;
    }
    setSaving(true);
    try {
      await api.updateAppointment(appt.id, patch);
      toast('success', slot ? 'Appointment rescheduled.' : 'Appointment updated.');
      onSaved();
    } catch (err) {
      toast('error', `Could not update appointment: ${errorMessage(err)}`);
      if (errorCode(err) === 'APPOINTMENT_CONFLICT') {
        setSlot(null);
        slots.reload();
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Visitor name" htmlFor="af-visitorName"><input {...bind('visitorName')} autoComplete="off" /></Field></div>
        <Field label="Visitor email" htmlFor="af-visitorEmail" error={emailError}><input {...bind('visitorEmail')} type="email" autoComplete="off" aria-invalid={!!emailError} /></Field>
        <Field label="Visitor phone" htmlFor="af-visitorPhone"><input {...bind('visitorPhone')} type="tel" autoComplete="off" /></Field>
        <div className="sm:col-span-2"><Field label="Notes" htmlFor="af-notes"><textarea {...bind('notes')} rows={3} /></Field></div>
      </div>

      <fieldset className="mt-5 rounded-lg border border-slate-600/60 p-4">
        <legend className="px-1 text-xs font-semibold uppercase tracking-wide text-muted">Reschedule (optional)</legend>
        <p className="mb-3 text-sm">Currently {dateTime(appt.start)}.</p>
        <Field label="New date" htmlFor="af-date">
          <input id="af-date" type="date" className="input" min={day()} value={date} onChange={(e) => { setDate(e.target.value); setSlot(null); }} />
        </Field>
        {date && (
          <div className="mt-3">
            {slots.loading ? (
              <Loading label="Loading free slots…" />
            ) : slots.error ? (
              <ErrorState message={slots.error} onRetry={slots.reload} />
            ) : free.length === 0 ? (
              <p className="p-4 text-center text-sm text-muted">No free slots on this date. Pick another day.</p>
            ) : (
              <div role="radiogroup" aria-label="Available slots" className="grid gap-2 sm:grid-cols-2">
                {free.map((s) => (
                  <button
                    key={s.start}
                    type="button"
                    role="radio"
                    aria-checked={slot?.start === s.start}
                    onClick={() => setSlot(slot?.start === s.start ? null : s)}
                    className={`rounded-lg border px-3 py-2 text-left text-sm ${slot?.start === s.start ? 'border-electric bg-electric/10 text-electric' : 'border-slate-600 hover:bg-slate'}`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            )}
            {slots.data?.timezone && <p className="mt-2 text-xs text-muted">Slot times are shown in the agency timezone ({slots.data.timezone}).</p>}
          </div>
        )}
      </fieldset>

      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
        <button type="submit" className="btn-primary" disabled={saving}>{saving ? 'Saving…' : slot ? 'Save and reschedule' : 'Save changes'}</button>
      </div>
    </form>
  );
}

export default function Appointments() {
  const toast = useToast();
  const [tab, setTab] = useState<'upcoming' | 'past'>('upcoming');
  const [updating, setUpdating] = useState<string | null>(null);
  const [editing, setEditing] = useState<Appointment | null>(null);
  const [deleting, setDeleting] = useState<Appointment | null>(null);
  const [busy, setBusy] = useState(false);

  // Server-side split with date_from / date_to (date-only, one-day overlap), refined to the minute below.
  // sort_by is not sent: the contract lists no allowed sort fields for appointments, so rows are ordered here.
  const up = useAsync(() => api.appointments({ page: 1, pageSize: MAX_PAGE_SIZE, date_from: day() }), []);
  const old = useAsync(() => api.appointments({ page: 1, pageSize: MAX_PAGE_SIZE, date_to: day(1) }), []);
  const reload = () => {
    up.reload();
    old.reload();
  };

  const { upcoming, past } = useMemo(() => {
    const now = Date.now();
    return {
      upcoming: (up.data?.items ?? []).filter((a) => isUpcoming(a.start, now)).sort((a, b) => time(a.start) - time(b.start)),
      past: (old.data?.items ?? []).filter((a) => !isUpcoming(a.start, now)).sort((a, b) => time(b.start) - time(a.start)),
    };
  }, [up.data, old.data]);
  const active = tab === 'upcoming' ? up : old;
  const rows = tab === 'upcoming' ? upcoming : past;

  const changeStatus = async (a: Appointment, status: string) => {
    setUpdating(a.id);
    try {
      await api.updateAppointment(a.id, { status });
      toast('success', `Appointment marked ${status.replace('_', ' ')}.`);
      reload();
    } catch (err) {
      toast('error', `Could not update appointment: ${errorMessage(err)}`);
    } finally {
      setUpdating(null);
    }
  };

  const confirmDelete = async () => {
    if (!deleting) return;
    setBusy(true);
    try {
      await api.deleteAppointment(deleting.id);
      toast('success', 'Appointment deleted.');
      setDeleting(null);
      reload();
    } catch (err) {
      toast('error', `Could not delete appointment: ${errorMessage(err)}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader title="Appointments" subtitle="Viewing requests booked through the assistant (demo data)." />

      <div role="tablist" aria-label="Appointment period" className="mb-4 inline-flex rounded-lg border border-slate-600 p-1">
        {(['upcoming', 'past'] as const).map((t) => (
          <button
            key={t}
            role="tab"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={`rounded-md px-4 py-1.5 text-sm font-semibold capitalize ${tab === t ? 'bg-slate text-electric' : 'text-muted hover:text-warm'}`}
          >
            {t} ({t === 'upcoming' ? upcoming.length : past.length})
          </button>
        ))}
      </div>

      {active.data && active.data.total > active.data.items.length && (
        <p className="mb-3 rounded-lg border border-gold/30 bg-gold/10 p-3 text-xs text-gold">
          Showing {active.data.items.length} of {active.data.total} {tab} appointments (the API returns at most {MAX_PAGE_SIZE} per page).
        </p>
      )}

      <div className="card overflow-hidden">
        <AsyncBoundary loading={active.loading} error={active.error} onRetry={active.reload} empty={rows.length === 0} emptyTitle={`No ${tab} appointments`} emptyHint={tab === 'upcoming' ? 'Viewings booked through the assistant will appear here.' : undefined}>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px]">
              <thead className="border-b border-slate-600/60">
                <tr>
                  <th className="th">When</th><th className="th">Visitor</th><th className="th">Property</th>
                  <th className="th">Lead</th><th className="th">Status</th><th className="th"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-600/50">
                {rows.map((a) => {
                  const options = STATUSES.includes(a.status) ? STATUSES : [a.status, ...STATUSES];
                  return (
                    <tr key={a.id} className="hover:bg-slate/40">
                      <td className="td whitespace-nowrap">
                        <p className="font-semibold">{dateTime(a.start)}</p>
                        {a.end && <p className="text-xs text-muted">until {dateTime(a.end)}</p>}
                      </td>
                      <td className="td">
                        {orDash(a.visitorName)}
                        {a.visitorEmail && <p className="text-xs text-muted">{a.visitorEmail}</p>}
                        {a.visitorPhone && <p className="text-xs text-muted">{a.visitorPhone}</p>}
                      </td>
                      <td className="td">
                        {a.propertyTitle ?? (a.propertyId ? <span className="text-muted">Property unavailable</span> : <span className="text-muted">No property selected</span>)}
                        {a.notes && <p className="max-w-xs truncate text-xs text-muted" title={a.notes}>{a.notes}</p>}
                      </td>
                      <td className="td">{a.leadId ? <Link to={`/leads/${a.leadId}`} className="text-electric hover:underline">View lead</Link> : <span className="text-muted">—</span>}</td>
                      <td className="td">
                        <div className="flex items-center gap-2">
                          <StatusBadge status={a.status} />
                          <label className="sr-only" htmlFor={`st-${a.id}`}>Change status</label>
                          <select
                            id={`st-${a.id}`}
                            className="input w-auto py-1 text-xs"
                            value={a.status}
                            disabled={updating === a.id}
                            onChange={(e) => changeStatus(a, e.target.value)}
                          >
                            {options.map((s) => <option key={s} value={s}>{titleCase(s)}</option>)}
                          </select>
                        </div>
                      </td>
                      <td className="td">
                        <div className="flex justify-end gap-1">
                          <button className="btn-ghost px-2" aria-label={`Edit appointment for ${a.visitorName ?? 'visitor'}`} onClick={() => setEditing(a)}><Pencil className="h-4 w-4" /></button>
                          <button className="btn-danger px-2" aria-label={`Delete appointment for ${a.visitorName ?? 'visitor'}`} onClick={() => setDeleting(a)}><Trash2 className="h-4 w-4" /></button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </AsyncBoundary>
      </div>

      <p className="mt-3 text-xs text-muted">
        New viewings are booked by visitors on the customer site. Here you can edit details, change status, reschedule to a free slot (the backend re-checks for double booking) or delete.
      </p>

      {editing && (
        <Modal title="Edit appointment" onClose={() => setEditing(null)}>
          <AppointmentEditor appt={editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />
        </Modal>
      )}

      {deleting && (
        <Modal title="Delete appointment?" onClose={() => setDeleting(null)}>
          <p className="text-sm">This removes the booking for {dateTime(deleting.start)}. To keep a record, change its status to “cancelled” instead.</p>
          <div className="mt-6 flex justify-end gap-2">
            <button className="btn-ghost" onClick={() => setDeleting(null)}>Keep</button>
            <button className="btn-danger" onClick={confirmDelete} disabled={busy}>{busy ? 'Deleting…' : 'Delete'}</button>
          </div>
        </Modal>
      )}
    </>
  );
}
