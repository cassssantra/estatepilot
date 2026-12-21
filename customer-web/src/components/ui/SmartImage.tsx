import { useState } from 'react';
import { cx } from '../../lib/format';

interface Props {
  src?: string;
  fallback: string;
  alt: string;
  className?: string;
  eager?: boolean;
}

/** Keep image failure local to its current source; use bundled fallbacks. */
export default function SmartImage({ src, fallback, alt, className, eager }: Props) {
  const [failed, setFailed] = useState<string | null>(null);
  const current = src && failed !== src ? src : fallback;
  return (
    <img
      src={current}
      alt={alt}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
      onError={() => { if (src && current !== fallback) setFailed(src); }}
      className={cx('h-full w-full object-cover', className)}
    />
  );
}
