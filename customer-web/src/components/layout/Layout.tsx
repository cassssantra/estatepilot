import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { ArrowUpRight, Lock, Menu, Sparkles, X } from 'lucide-react';
import { CRM_URL } from '../../api/config';
import FloatingConcierge from '../chat/FloatingConcierge';
import { cx } from '../../lib/format';

const NAV = [
  { to: '/', label: 'Home', end: true },
  { to: '/properties', label: 'Properties' },
  { to: '/about', label: 'About' },
  { to: '/concierge', label: 'AI Concierge' },
];

function Logo() {
  return (
    <Link to="/" className="skyline-logo" aria-label="Skyline Realty home">
      <span className="skyline-symbol" aria-hidden><i /><i /><i /></span>
      <span>SKYLINE<span className="logo-sub">REALTY</span></span>
    </Link>
  );
}

function AdminLoginLink() {
  return <a href={`${CRM_URL}/`} target="_blank" rel="noopener noreferrer" className="admin-link"><Lock size={14} aria-hidden /> Admin login <ArrowUpRight size={13} aria-hidden /></a>;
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
    <header className={cx('skyline-header', (scrolled || open || pathname !== '/') && 'skyline-header-solid')}>
      <div className="header-inner container-x">
        <Logo />
        <nav className="desktop-nav" aria-label="Primary">
          {NAV.map((n) => <NavLink key={n.to} to={n.to} end={n.end} className={({ isActive }) => cx('nav-link', isActive && 'active')}>{n.label}</NavLink>)}
        </nav>
        <div className="header-right"><AdminLoginLink /><Link to="/concierge" className="header-cta"><Sparkles size={15} aria-hidden /> Let's talk <ArrowUpRight size={15} aria-hidden /></Link></div>
        <button className="mobile-menu" onClick={() => setOpen(v => !v)} aria-expanded={open} aria-controls="mobile-nav" aria-label={open ? 'Close menu' : 'Open menu'}>{open ? <X /> : <Menu />}</button>
      </div>
      {open && <nav id="mobile-nav" className="mobile-nav container-x" aria-label="Mobile">{NAV.map(n => <NavLink key={n.to} to={n.to} end={n.end} className="nav-link">{n.label}</NavLink>)}<AdminLoginLink /></nav>}
    </header>
  );
}

function Footer() {
  return (
    <footer className="skyline-footer">
      <div className="container-x">
        <div className="footer-top">
          <div><p className="eyebrow">Your next chapter</p><h2>Let's find where<br />you <em>belong.</em></h2></div>
          <Link to="/concierge" className="btn-primary"><Sparkles size={17} aria-hidden /> Talk to the concierge <ArrowUpRight size={17} aria-hidden /></Link>
        </div>
        <div className="footer-middle">
          <Logo />
          <nav aria-label="Footer">{NAV.map(n => <Link key={n.to} to={n.to}>{n.label}</Link>)}</nav>
          <p>Fictional Miami agency · EstatePilot AI demo.<br />All listings, prices and bookings are fictional. Photography is illustrative.</p>
        </div>
        <div className="footer-bottom"><span>© {new Date().getFullYear()} Skyline Realty</span><span>Built as an AI-powered property experience</span><AdminLoginLink /></div>
      </div>
    </footer>
  );
}

export default function Layout() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo(0, 0); }, [pathname]);
  return (
    <div className="skyline-site min-h-dvh"><a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 z-[60] bg-midnight p-3">Skip to content</a>
      <Header /><main id="main"><Outlet /></main><Footer /><FloatingConcierge />
    </div>
  );
}
