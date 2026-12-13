import { useEffect, useRef } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { Maximize2, MessageCircle, X } from 'lucide-react';
import { useChat } from './ChatContext';
import ChatWindow from './ChatWindow';
import { useReducedMotionPref } from '../../hooks/useReducedMotion';

export default function FloatingConcierge() {
  const { open, setOpen } = useChat();
  const { pathname } = useLocation();
  const reduced = useReducedMotionPref();
  const btnRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
        btnRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, setOpen]);

  // The full-page concierge already shows the chat.
  if (pathname.startsWith('/concierge')) return null;

  return (
    <>
      <AnimatePresence>
        {open && (
          <motion.section
            role="dialog"
            aria-label="AI concierge"
            initial={reduced ? false : { opacity: 0, y: 24, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={reduced ? { opacity: 0 } : { opacity: 0, y: 24 }}
            transition={{ duration: 0.25 }}
            className="fixed inset-x-3 bottom-24 z-50 flex h-[min(620px,calc(100dvh-8rem))] flex-col overflow-hidden rounded-3xl border border-white/15 bg-deep shadow-lift sm:inset-x-auto sm:right-6 sm:w-[400px]"
          >
            <header className="flex items-center justify-between border-b border-white/10 px-4 py-3">
              <div>
                <p className="text-sm font-semibold">Skyline Concierge</p>
                <p className="text-[11px] text-muted">AI assistant · demo</p>
              </div>
              <div className="flex items-center gap-1">
                <Link
                  to="/concierge"
                  onClick={() => setOpen(false)}
                  className="rounded-full p-2 text-muted hover:bg-white/10 hover:text-warm"
                  aria-label="Open full-page concierge"
                >
                  <Maximize2 className="h-4 w-4" aria-hidden />
                </Link>
                <button
                  onClick={() => setOpen(false)}
                  className="rounded-full p-2 text-muted hover:bg-white/10 hover:text-warm"
                  aria-label="Close concierge"
                >
                  <X className="h-4 w-4" aria-hidden />
                </button>
              </div>
            </header>
            <ChatWindow className="min-h-0 flex-1" />
          </motion.section>
        )}
      </AnimatePresence>

      <button
        ref={btnRef}
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        aria-label={open ? 'Close AI concierge' : 'Open AI concierge'}
        className="fixed bottom-6 right-5 z-50 flex h-14 items-center gap-2 rounded-full bg-electric px-5 text-sm font-semibold text-white shadow-lift transition hover:bg-[#5a9bff] sm:right-6"
      >
        {open ? <X className="h-5 w-5" aria-hidden /> : <MessageCircle className="h-5 w-5" aria-hidden />}
        <span className="hidden sm:inline">{open ? 'Close' : 'Ask the concierge'}</span>
      </button>
    </>
  );
}
