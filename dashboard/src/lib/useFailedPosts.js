import { useEffect, useState } from 'react';
import { apiJson } from './api';

const CHECK_MS = 5 * 60_000;
const SEEN = 'openshorts_seen_failed_posts';

const readSeen = () => {
  try { return JSON.parse(localStorage.getItem(SEEN)) || []; } catch { return []; }
};

// The member's failed posts they have not looked at yet. `watching`: the
// schedule is open, so whatever fails is seen right away.
export default function useFailedPosts(enabled, watching) {
  const [failed, setFailed] = useState([]);
  const [seen, setSeen] = useState(readSeen);

  useEffect(() => {
    if (!enabled) return undefined;
    const check = () => {
      if (document.hidden) return;
      apiJson('/api/repliz/schedule?status=error&limit=100')
        .then((d) => setFailed(d.posts)).catch(() => { /* next round */ });
    };
    check();
    const id = setInterval(check, CHECK_MS);
    document.addEventListener('visibilitychange', check);
    return () => { clearInterval(id); document.removeEventListener('visibilitychange', check); };
  }, [enabled]);

  const markSeen = () => {
    const ids = failed.map((p) => p.id);
    setSeen(ids);
    try { localStorage.setItem(SEEN, JSON.stringify(ids)); } catch { /* private mode */ }
  };
  useEffect(() => { if (watching && failed.length > 0) markSeen(); }, [watching, failed]);

  return { unseen: failed.filter((p) => !seen.includes(p.id)), markSeen };
}
