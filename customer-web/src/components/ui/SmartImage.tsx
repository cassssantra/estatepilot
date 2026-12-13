import { useState } from 'react';
import { cx } from '../../lib/format';

interface Props {
  src?: string;
  fallback: string;
  alt: string;
  className?: string;
  eager?: boolean;
}

/** Lazy image that gracefully falls back to a local placeholder if the source is missing. */
export default function SmartImage({ src, fallback, alt, className, eager }: Props) {
  const [failed, setFailed] = useState(!src);
  return (
    <img
      src={failed || !src ? fallback : src}
      alt={alt}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
      onError={() => setFailed(true)}
      className={cx('h-full w-full object-cover', className)}
    />
  );
}
