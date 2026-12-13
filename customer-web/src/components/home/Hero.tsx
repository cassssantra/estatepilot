import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowRight, Sparkles } from 'lucide-react';
import SmartImage from '../ui/SmartImage';
import HeroVisual from './HeroVisual';
import { ASSETS } from '../../lib/assets';
import { useChat } from '../chat/ChatContext';
import { useReducedMotionPref } from '../../hooks/useReducedMotion';

export default function Hero() {
  const { setOpen } = useChat();
  const reduced = useReducedMotionPref();
  const fade = (delay: number) =>
    reduced
      ? {}
      : { initial: { opacity: 0, y: 18 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.7, delay } };

  return (
    <section className="relative isolate flex min-h-[100dvh] items-end overflow-hidden pb-16 pt-32 sm:items-center sm:pb-24">
      <div className="absolute inset-0 -z-10">
        <SmartImage
          src={ASSETS.hero.generated}
          fallback={ASSETS.hero.placeholder}
          alt=""
          eager
          className="opacity-80"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-midnight via-midnight/60 to-midnight/20" />
        <div className="absolute inset-0 bg-gradient-to-r from-midnight/90 via-midnight/40 to-transparent" />
      </div>
      <HeroVisual />

      <div className="container-x relative">
        <motion.p {...fade(0)} className="eyebrow">
          Miami · Skyline Realty
        </motion.p>
        <motion.h1
          {...fade(0.08)}
          className="mt-5 max-w-3xl text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl lg:text-7xl"
        >
          Find the Miami home that fits your life.
        </motion.h1>
        <motion.p {...fade(0.16)} className="mt-6 max-w-xl text-base leading-relaxed text-warm/80 sm:text-lg">
          Browse a curated collection, or simply tell our AI concierge what you need. It searches the
          Skyline inventory for you and books a private visit — only with times our system confirms.
        </motion.p>
        <motion.div {...fade(0.24)} className="mt-9 flex flex-wrap gap-3">
          <button className="btn-primary" onClick={() => setOpen(true)}>
            <Sparkles className="h-4 w-4" aria-hidden /> Talk to the concierge
          </button>
          <Link to="/properties" className="btn-ghost">
            Browse properties <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </motion.div>
        <p className="mt-8 text-xs text-muted">Demo experience · all properties are fictional.</p>
      </div>
    </section>
  );
}
