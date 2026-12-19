import { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import { useAuth } from '../auth/AuthContext';
import { CalendarClock, LayoutDashboard, Building2, Menu, MessagesSquare, Users, X, Info, LogOut } from 'lucide-react';

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/leads', label: 'Leads', icon: Users },
  { to: '/conversations', label: 'Conversations', icon: MessagesSquare },
  { to: '/properties', label: 'Properties', icon: Building2 },
  { to: '/appointments', label: 'Appointments', icon: CalendarClock },
];

export default function Layout() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const reduce = useReducedMotion();
  const { username, logout } = useAuth();
  const links = (
    <nav className="flex flex-col gap-1 px-3" aria-label="Main">
      {nav.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={() => setOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-semibold transition-colors ${isActive ? 'bg-slate text-electric' : 'text-muted hover:bg-slate/60 hover:text-warm'}`
          }
        >
          <Icon className="h-4 w-4" aria-hidden /> {label}
        </NavLink>
      ))}
      <div className="mt-4 border-t border-slate-600/60 px-3 pt-4">
        <p className="mb-2 truncate text-xs text-muted">Signed in as <span className="font-semibold text-warm">{username}</span></p>
        <button
          onClick={logout}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-semibold text-muted transition-colors hover:bg-slate/60 hover:text-warm"
        >
          <LogOut className="h-4 w-4" aria-hidden /> Sign out
        </button>
      </div>
    </nav>
  );
  const brand = (
    <div className="px-6 py-6">
      <p className="text-lg font-extrabold tracking-tight">
        Estate<span className="text-electric">Pilot</span> <span className="text-gold">CRM</span>
      </p>
      <p className="text-xs text-muted">Skyline Realty · Demo</p>
    </div>
  );
  return (
    <div className="flex min-h-full">
      <aside className="hidden w-60 shrink-0 border-r border-slate-600/60 bg-deep lg:block">
        {brand}
        {links}
      </aside>

      {open && (
        <div className="fixed inset-0 z-30 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
          <aside className="relative h-full w-64 bg-deep">
            <button className="absolute right-3 top-3 p-1 text-muted" aria-label="Close menu" onClick={() => setOpen(false)}>
              <X className="h-5 w-5" />
            </button>
            {brand}
            {links}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center gap-3 border-b border-slate-600/60 bg-deep px-4 py-3 lg:hidden">
          <button aria-label="Open menu" onClick={() => setOpen(true)}>
            <Menu className="h-5 w-5" />
          </button>
          <span className="font-extrabold">
            Estate<span className="text-electric">Pilot</span> CRM
          </span>
        </header>
        <div className="flex flex-wrap items-center gap-2 border-b border-gold/30 bg-gold/10 px-4 py-2 text-xs text-gold" role="note">
          <Info className="h-3.5 w-3.5 shrink-0" aria-hidden />
          <span>
            Demo environment: all properties, leads, agents, appointments and conversations are fictional. Do not enter real personal
            data.
          </span>
        </div>
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6 lg:p-8">
          <motion.div key={pathname} initial={reduce ? false : { opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.18 }}>
            <Outlet />
          </motion.div>
        </main>
      </div>
    </div>
  );
}
