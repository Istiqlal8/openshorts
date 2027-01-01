import React, { useEffect, useRef, useState } from 'react';

/** Loads only once it scrolls near: a week can hold over a hundred videos. */
export default function LazyVideo({ src, poster }) {
  const ref = useRef(null);
  const [near, setNear] = useState(false);
  useEffect(() => {
    const seen = new IntersectionObserver(([e]) => { if (e.isIntersecting) setNear(true); }, { rootMargin: '200px' });
    seen.observe(ref.current);
    return () => seen.disconnect();
  }, []);
  return (
    <video ref={ref} src={near ? src : undefined} poster={(near && poster) || undefined} preload="metadata" controls playsInline
      className="w-full aspect-[4/5] object-contain rounded-input bg-black" />
  );
}
