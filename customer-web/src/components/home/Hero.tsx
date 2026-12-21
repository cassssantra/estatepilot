import { useState, type PointerEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import { ArrowDown, ArrowRight, ArrowUpRight, ChevronLeft, ChevronRight, MapPin, Search, Sparkles } from 'lucide-react';
import { PHOTOS } from '../../lib/assets';
import { useChat } from '../chat/ChatContext';
import { useReducedMotionPref } from '../../hooks/useReducedMotion';

const SLIDES = [
  { image: PHOTOS.sunset, label: 'Architecture after hours', alt: 'Modern residence with illuminated glass facade and pool at twilight' },
  { image: PHOTOS.dusk, label: 'A different perspective', alt: 'Contemporary multi-level residence at blue hour' },
  { image: PHOTOS.miami, label: 'The Miami skyline', alt: 'Miami waterfront and high-rise buildings' },
];

export default function Hero() {
  const { setOpen } = useChat();
  const navigate = useNavigate();
  const reduced = useReducedMotionPref();
  const [slide, setSlide] = useState(0);
  const [query, setQuery] = useState('');
  const [listing, setListing] = useState('');
  const change = (direction: number) => setSlide((s) => (s + direction + SLIDES.length) % SLIDES.length);
  function move(e: PointerEvent<HTMLElement>) {
    if (reduced || e.pointerType !== 'mouse') return;
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty('--hero-x', `${((e.clientX - r.left) / r.width - .5) * 16}px`);
    e.currentTarget.style.setProperty('--hero-y', `${((e.clientY - r.top) / r.height - .5) * 10}px`);
  }
  function reset(e: PointerEvent<HTMLElement>) {
    e.currentTarget.style.setProperty('--hero-x', '0px');
    e.currentTarget.style.setProperty('--hero-y', '0px');
  }
  return (
    <section className="editorial-hero" onPointerMove={move} onPointerLeave={reset} aria-label="Skyline Realty">
      <div className="hero-media">
        <AnimatePresence initial={false}>
          <motion.img key={slide} src={SLIDES[slide].image} alt={SLIDES[slide].alt}
            initial={{ opacity: reduced ? 1 : 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: reduced ? 0 : .75 }} className="hero-photo" fetchPriority={slide === 0 ? 'high' : 'auto'} />
        </AnimatePresence>
      </div>
      <div className="hero-scrim" />
      <div className="hero-inner container-x">
        <div className="hero-kicker"><MapPin size={14} aria-hidden /> Miami, Florida <span /></div>
        <motion.div initial={reduced ? false : { opacity: 0, y: 22 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .7 }} className="hero-content">
          <div>
            <h1>Find your<br />kind of <em>extraordinary.</em></h1>
          </div>
          <div className="hero-aside">
            <p>A considered collection of Miami residences, with a personal AI concierge to bring your next home into focus.</p>
            <button className="btn-primary" onClick={() => setOpen(true)}><Sparkles size={17} aria-hidden /> Meet your concierge <ArrowUpRight size={16} aria-hidden /></button>
            <Link to="/properties" className="editorial-link">Explore the collection <ArrowUpRight size={17} aria-hidden /></Link>
          </div>
        </motion.div>
        <form className="hero-search" role="search" aria-label="Search properties" onSubmit={(e) => {
          e.preventDefault();
          const params = new URLSearchParams();
          if (query.trim()) params.set('q', query.trim());
          if (listing) params.set('listing', listing);
          navigate(`/properties${params.size ? '?' + params.toString() : ''}`);
        }}>
          <label><span>Location or keyword</span><div><MapPin size={17} aria-hidden /><input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Brickell, Miami Beach…" /></div></label>
          <label><span>I'm interested in</span><select value={listing} onChange={(e) => setListing(e.target.value)}><option value="">Buy or rent</option><option value="sale">Buying a home</option><option value="rent">Renting a home</option></select></label>
          <button className="btn-primary" type="submit"><Search size={17} aria-hidden /> Find properties <ArrowRight size={17} aria-hidden /></button>
        </form>
        <div className="hero-bottom">
          <a href="#featured-heading" className="hero-scroll"><ArrowDown size={16} aria-hidden /> Explore residences</a>
          <span className="hero-photo-caption">Illustrative architecture · fictional inventory</span>
          <div className="hero-controls" aria-label="Hero photographs">
            <button onClick={() => change(-1)} aria-label="Previous photograph"><ChevronLeft size={19} /></button>
            <span aria-live="polite">{String(slide + 1).padStart(2, '0')} / 0{SLIDES.length}<span className="sr-only"> — {SLIDES[slide].label}</span></span>
            <button onClick={() => change(1)} aria-label="Next photograph"><ChevronRight size={19} /></button>
          </div>
        </div>
      </div>
    </section>
  );
}
