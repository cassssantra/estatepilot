import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { Lock, Menu, X } from 'lucide-react';
import { CRM_URL } from '../../api/config';
import FloatingConcierge from '../chat/FloatingConcierge';
import { cx } from '../../lib/format';

const NAV = [
  { to: '/', label: 'Home', end: true },
  { to: '/properties', label: 'Properties' },
  { to: '/concierge', label: 'AI Concierge' },
  { to: '/about', label: 'About' },
];

function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="Skyline Realty home">
      <svg viewBox="0 0 32 32" className="h-8 w-8" aria-hidden>
        <rect width="32" height="32" rx="8" fill="#0B1728" stroke="rgba(255,255,255,.12)" />
        <path d="M6 22 16 8l10 14" fill="none" stroke="#C6A66B" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx="16" cy="19" r="2.2" fill="#70D7F2" />
      </svg>
      <span className="text-sm font-bold tracking-[0.18em]">SKYLINE REALTY</span>
    </Link>
  );
}

function AdminLoginLink({ mobile = false }: { mobile?: boolean }) {
  return (
    <a
      href={`${CRM_URL}/`}
      target="_blank"
      rel="noopener noreferrer"
      className={cx(
        'inline-flex items-center gap-1.5 text-sm transition hover:text-warm',
        mobile ? 'rounded-xl px-3 py-3 text-base text-gold hover:bg-white/5' : 'rounded-full border border-gold/40 px-3.5 py-1.5 text-gold',
      )}
    >
      <Lock className="h-3.5 w-3.5" aria-hidden />
      Admin Login
    </a>
  );
}

function Header() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on();
    window.addEventListener('scroll', on, { passive: true });
    return () => window.removeEventListener('scroll', on);
  }, []);

  return (
    <header
      className={cx(
        'fixed inset-x-0 top-0 z-40 transition',
        scrolled || open ? 'border-b border-white/10 bg-midnight/90 backdrop-blur' : 'bg-transparent',
      )}
    >
      <div className="container-x flex h-16 items-center justify-between">
        <Logo />
        <nav aria-label="Primary" className="hidden items-center gap-8 md:flex">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className={({ isActive }) =>
                cx('text-sm transition hover:text-warm', isActive ? 'text-warm' : 'text-muted')
              }
            >
              {n.label}
            </NavLink>
          ))}
          <AdminLoginLink />
        </nav>
        <button
          className="rounded-full p-2 md:hidden"
          aria-label={open ? 'Close menu' : 'Open menu'}
          aria-expanded={open}
          aria-controls="mobile-nav"
          onClick={() => setOpen((v) => !v)}
        >
          {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label="Mobile" className="container-x flex flex-col gap-1 pb-5 md:hidden">
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              className="rounded-xl px-3 py-3 text-base text-warm hover:bg-white/5"
            >
              {n.label}
            </NavLink>
          ))}
          <AdminLoginLink mobile />
        </nav>
      )}
    </header>
  );
}

function Footer() {
  return (
    <footer className="border-t border-white/10 bg-deep">
      <div className="container-x grid gap-10 py-14 md:grid-cols-3">
        <div className="space-y-4">
          <Logo />
          <p className="max-w-xs text-sm text-muted">
            A fictional premium Miami agency, built as a demo of an AI-assisted property experience.
          </p>
        </div>
        <nav aria-label="Footer" className="grid grid-cols-2 gap-3 text-sm text-muted md:justify-self-center">
          {NAV.map((n) => (
            <Link key={n.to} to={n.to} className="hover:text-warm">
              {n.label}
            </Link>
          ))}
        </nav>
        <p className="rounded-2xl border border-gold/30 bg-gold/5 p-4 text-xs leading-relaxed text-muted">
          <strong className="text-gold">Demo disclaimer.</strong> Skyline Realty, its agents, properties, prices,
          appointments and conversations are entirely fictional demo data. Nothing here is a verified live listing
          or an actual available property, and no real visit or sale will result.
        </p>
      </div>
      <div className="border-t border-white/5 py-5 text-center text-xs text-muted">
        © {new Date().getFullYear()} Skyline Realty (fictional) · EstatePilot AI demo
      </div>
    </footer>
  );
}

export default function Layout() {
  const { pathname } = useLocation();
  useEffect(() => {
  window.scrollTo(0, 0);
}, [pathname]);
  return (
    <div className="min-h-dvh">
      <a
        href="#main"
        className="sr-only z-[60] rounded bg-electric px-4 py-2 text-white focus:not-sr-only focus:fixed focus:left-4 focus:top-4"
      >
        Skip to content
      </a>
      <Header />
      <main id="main">
        <Outlet />
      </main>
      <Footer />
      <FloatingConcierge />
    </div>
  );
}
