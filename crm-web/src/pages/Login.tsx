import { useState, type FormEvent } from 'react';
import { Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock } from 'lucide-react';
import { useAuth } from '../auth/AuthContext';
import { errorMessage } from '../api/client';

// These are intentionally public credentials for an isolated demo deployment only.
const demoUsername = (import.meta.env.VITE_DEMO_USERNAME as string | undefined)?.trim() || '';
const demoPassword = (import.meta.env.VITE_DEMO_PASSWORD as string | undefined) || '';

export default function Login() {
  const { username: signedIn, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from || '/';

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (signedIn) return <Navigate to={from} replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await login(username.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(errorMessage(err));
      setPassword('');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center p-4">
      <form
        onSubmit={onSubmit}
        className="w-full max-w-sm space-y-5 rounded-2xl border border-slate-600/60 bg-deep p-8 shadow-xl"
        aria-labelledby="login-title"
      >
        <div className="text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-slate text-gold">
            <Lock className="h-5 w-5" aria-hidden />
          </div>
          <h1 id="login-title" className="text-xl font-extrabold tracking-tight">
            Estate<span className="text-electric">Pilot</span> <span className="text-gold">CRM</span>
          </h1>
          <p className="mt-1 text-sm text-muted">Admin sign in · Skyline Realty</p>
        </div>

        {demoUsername && demoPassword && (
          <section aria-label="Demo login credentials" className="space-y-3 rounded-xl border border-gold/40 bg-gold/10 p-4">
            <div>
              <h2 className="text-sm font-bold text-gold">Try the CRM demo</h2>
              <p className="mt-1 text-xs text-muted">Use these demo credentials to explore the dashboard.</p>
            </div>
            <dl className="space-y-2 text-sm">
              <div className="flex items-start justify-between gap-3">
                <dt className="text-muted">Username</dt>
                <dd className="break-all text-right font-mono font-semibold text-warm">{demoUsername}</dd>
              </div>
              <div className="flex items-start justify-between gap-3">
                <dt className="text-muted">Password</dt>
                <dd className="break-all text-right font-mono font-semibold text-warm">{demoPassword}</dd>
              </div>
            </dl>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                setUsername(demoUsername);
                setPassword(demoPassword);
                setError(null);
              }}
              className="w-full rounded-lg border border-gold/50 px-3 py-2 text-sm font-bold text-gold transition hover:bg-gold/10 disabled:opacity-50"
            >
              Use demo credentials
            </button>
            <p className="text-xs text-muted">Demo data only. Please do not enter real client information.</p>
          </section>
        )}

        {error && (
          <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">
            {error}
          </p>
        )}

        <label className="block text-sm font-semibold">
          Username
          <input
            className="mt-1.5 w-full rounded-lg border border-slate-600/60 bg-slate px-3 py-2.5 text-sm outline-none focus:border-electric"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            autoFocus
            required
            maxLength={128}
          />
        </label>

        <label className="block text-sm font-semibold">
          Password
          <div className="relative mt-1.5">
            <input
              className="w-full rounded-lg border border-slate-600/60 bg-slate px-3 py-2.5 pr-11 text-sm outline-none focus:border-electric"
              type={show ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
              maxLength={256}
            />
            <button
              type="button"
              onClick={() => setShow((v) => !v)}
              className="absolute inset-y-0 right-0 px-3 text-muted hover:text-warm"
              aria-label={show ? 'Hide password' : 'Show password'}
            >
              {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
        </label>

        <button
          type="submit"
          disabled={busy || !username || !password}
          className="w-full rounded-lg bg-electric px-4 py-2.5 text-sm font-bold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </div>
  );
}
