import React, { useEffect, useState } from 'react';
import { RotateCcw, X } from 'lucide-react';

const CHECK_MS = 60_000;
const BUNDLE = /\/assets\/main-[\w-]+\.js/;

// The bundle this tab runs against the one the server hands out now. The name
// carries a hash of the content, so it only changes with the dashboard.
const running = [...document.scripts].map((s) => s.src.match(BUNDLE)?.[0]).find(Boolean);

async function serverBundle() {
  const res = await fetch('/', { cache: 'no-store' });
  return res.ok ? (await res.text()).match(BUNDLE)?.[0] : null;
}

// Offers a reload, bottom right, once a newer dashboard is live.
export default function UpdateNotice() {
  const [latest, setLatest] = useState(null);
  const [dismissed, setDismissed] = useState(null);

  useEffect(() => {
    if (!running) return undefined; // dev server
    const check = () => {
      if (document.hidden) return;
      serverBundle().then((b) => { if (b) setLatest(b); }).catch(() => { /* deploying or offline: next round */ });
    };
    check();
    const id = setInterval(check, CHECK_MS);
    document.addEventListener('visibilitychange', check);
    return () => { clearInterval(id); document.removeEventListener('visibilitychange', check); };
  }, []);

  if (!latest || latest === running || latest === dismissed) return null;
  return (
    <div role="status" className="fixed right-4 bottom-20 md:bottom-4 z-50 w-60 card bg-paper2 border-rule2 p-4 shadow-2xl animate-fade">
      <button onClick={() => setDismissed(latest)} aria-label="Close" className="absolute top-3 right-3 text-muted hover:text-ink">
        <X size={14} />
      </button>
      <p className="eyebrow flex items-center gap-2 mb-1.5">
        <span className="w-1.5 h-1.5 rounded-full bg-brass animate-pulse" /> UPDATE
      </p>
      <p className="font-display lowercase text-xl text-ink mb-3">new version is here</p>
      <button onClick={() => window.location.reload()} className="btn-primary w-full py-2 text-sm">
        <RotateCcw size={14} /> reload
      </button>
    </div>
  );
}
