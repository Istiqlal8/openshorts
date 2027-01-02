import { useEffect, useState } from 'react';
import useSavedMusic from './useSavedMusic';
import useTrendingMusic from './useTrendingMusic';

const matches = (track, q) => `${track.name} ${track.artist}`.toLowerCase().includes(q.trim().toLowerCase());

// Saved and trending tracks behind one search box, paged here.
// `start`: the view to open on, 'saved' giving way to 'trending' while nothing is saved.
export default function useMusicBrowser(start, pageSize) {
  const saved = useSavedMusic();
  const [view, setView] = useState(start === 'saved' ? null : start); // null: not known yet
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const trending = useTrendingMusic(view === 'trending', q.trim() !== '');
  const source = view === 'trending' ? trending : saved;

  useEffect(() => {
    // Settled once, so saving a first track does not switch the list.
    if (!view && (saved.tracks || saved.error)) setView(saved.tracks?.length ? 'saved' : 'trending');
  }, [view, saved.tracks, saved.error]);
  useEffect(() => setPage(1), [view, q, trending.period, trending.genre]);
  const found = (source.tracks || []).filter((t) => matches(t, q));
  const pages = Math.max(1, Math.ceil(found.length / pageSize));
  const current = Math.min(page, pages); // the last page may have been emptied
  return {
    view, setView, q, setQ, trending, saved, page: current, setPage, pages,
    loading: source.busy || (!source.tracks && !source.error), error: source.error || saved.error,
    shown: found.slice((current - 1) * pageSize, current * pageSize),
  };
}
