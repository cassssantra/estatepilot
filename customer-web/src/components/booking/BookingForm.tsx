import { useState, type FormEvent } from 'react';
import { CheckCircle2, Loader2, TriangleAlert } from 'lucide-react';
import { api } from '../../api/client';
import { ApiError, type AppointmentSummary, type Slot } from '../../api/types';
import { appointmentStatusLabel, formatSlotDay, formatSlotTime, slotTzName } from '../../lib/format';

interface Props {
  slot: Slot;
  propertyId?: string | null;
  conversationId?: string | null;
  leadId?: string | null;
  onBooked?: (a: AppointmentSummary) => void;
  onConflict?: () => void;
  onCancel?: () => void;
}

/**
 * Contact details are optional. Follow-up consent is a separate, explicit, unchecked-by-default
 * checkbox and is never inferred from supplying an email or phone number.
 */
export default function BookingForm({ slot, propertyId, conversationId, leadId, onBooked, onConflict, onCancel }: Props) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [done, setDone] = useState<AppointmentSummary | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const appt = await api.bookAppointment({
        slot,
        propertyId,
        conversationId,
        leadId,
        visitorName: name.trim() || undefined,
        visitorEmail: email.trim() || undefined,
        visitorPhone: phone.trim() || undefined,
        followUpConsent: consent,
      });
      setDone(appt);
      onBooked?.(appt);
    } catch (err) {
      const apiErr = err instanceof ApiError ? err : new ApiError('server', 'Unexpected error');
      setError(apiErr);
    } finally {
      setBusy(false);
    }
  }

  // Confirmation is shown ONLY after the backend has persisted the booking.
  if (done) {
    const confirmed = done.status === 'confirmed';
    return (
      <div role="status" className="rounded-2xl border border-cyan-soft/30 bg-cyan-soft/10 p-5">
        <p className="flex items-center gap-2 font-semibold">
          <CheckCircle2 className="h-5 w-5 text-cyan-soft" aria-hidden /> {confirmed ? 'Visit confirmed' : 'Visit request received'}
        </p>
        <p className="mt-2 text-sm text-muted">
          {formatSlotDay(done.start || slot.start, slot.timezone)} at {formatSlotTime(done.start || slot.start, slot.timezone)}{' '}
          {slotTzName(done.start || slot.start, slot.timezone)}
          {done.status ? ` · ${appointmentStatusLabel(done.status)}` : ''}
        </p>
        <p className="mt-2 text-xs text-muted">Demo booking — no real property visit will take place.</p>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <p className="text-sm">
        <span className="font-semibold">{formatSlotDay(slot.start, slot.timezone)}</span> ·{' '}
        {formatSlotTime(slot.start, slot.timezone)} – {formatSlotTime(slot.end, slot.timezone)}{' '}
        {slotTzName(slot.start, slot.timezone)}
      </p>
      <p className="text-xs text-muted">
        Contact details are optional. Share only what you are comfortable with.
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm">
          <span className="mb-1 block text-muted">Name (optional)</span>
          <input className="field" value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" />
        </label>
        <label className="text-sm">
          <span className="mb-1 block text-muted">Email (optional)</span>
          <input
            className="field"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />
        </label>
        <label className="text-sm sm:col-span-2">
          <span className="mb-1 block text-muted">Phone (optional)</span>
          <input
            className="field"
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            autoComplete="tel"
          />
        </label>
      </div>
      <label className="flex items-start gap-3 text-sm text-muted">
        <input
          type="checkbox"
          checked={consent}
          onChange={(e) => setConsent(e.target.checked)}
          className="mt-1 h-4 w-4 accent-electric"
        />
        <span>I agree that Skyline Realty may follow up with me using the details above. (Optional.)</span>
      </label>

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-xl bg-red-500/10 p-3 text-sm text-red-200">
          <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          <span>
            {error.kind === 'conflict'
              ? 'That time was just taken. Please choose another slot.'
              : error.kind === 'offline'
                ? 'Booking is unavailable while the service is offline.'
                : error.message}
          </span>
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <button className="btn-primary" disabled={busy || error?.kind === 'conflict'} type="submit">
          {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
          Request this time
        </button>
        {error?.kind === 'conflict' && onConflict && (
          <button type="button" className="btn-primary" onClick={onConflict}>
            See other times
          </button>
        )}
        {onCancel && (
          <button type="button" className="btn-ghost" onClick={onCancel}>
            Back
          </button>
        )}
      </div>
    </form>
  );
}
