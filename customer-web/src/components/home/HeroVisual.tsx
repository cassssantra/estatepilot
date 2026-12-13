import { Suspense, lazy, useEffect, useRef, useState } from 'react';
import { useIsSmallScreen, useReducedMotionPref } from '../../hooks/useReducedMotion';

const HeroScene = lazy(() => import('../three/HeroScene'));

/** Mounts the 3D scene only when visible, on larger screens, and without reduced-motion preference. */
export default function HeroVisual() {
  const small = useIsSmallScreen();
  const reduced = useReducedMotionPref();
  const [visible, setVisible] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || !('IntersectionObserver' in window)) return;
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { threshold: 0.1 });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  const enable3D = !small && !reduced && visible && supportsWebGL();

  return (
    <div ref={ref} className="pointer-events-none absolute inset-y-0 right-0 hidden w-1/2 md:block">
      {enable3D && (
        <Suspense fallback={null}>
          <div className="pointer-events-auto h-full w-full">
            <HeroScene />
          </div>
        </Suspense>
      )}
    </div>
  );
}

function supportsWebGL(): boolean {
  try {
    const c = document.createElement('canvas');
    return Boolean(c.getContext('webgl2') || c.getContext('webgl'));
  } catch {
    return false;
  }
}
