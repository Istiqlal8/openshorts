import { useEffect, useRef, useState } from 'react';
import { apiJson } from './api';

const PAGE_SIZE = 6;
export const PERIODS = [['1DAY', 'Today'], ['7DAY', '7 days'], ['30DAY', '30 days'], ['90DAY', '90 days']];
export const GENRES = [
  ['ALL', 'All genres'], ['POP', 'Pop'], ['HIP_HOP/RAP', 'Hip hop'], ['R&B/SOUL', 'R&B'], ['ROCK', 'Rock'],
  ['ELECTRONIC', 'Electronic'], ['WORLD_MUSIC', 'World & Islamic'], ['DEVOTIONAL', 'Devotional'],
  ['ARABIC_POP', 'Arabic pop'], ['CHILDHOOD', 'Kids'], ['LO-FI', 'Lo-fi'],
  ['EASY_LISTENING', 'Easy listening'], ['BGM', 'Background'],
];

const matches = (track, q) => `${track.name} ${track.artist}`.toLowerCase().includes(q.trim().toLowerCase());

// TikTok's trending tracks, searched and paged here: Repliz sends a whole chart at once.
export default function useTrendingMusic() {
  const [period, setPeriod] = useState('7DAY');
  const [genre, setGenre] = useState('ALL');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const [tracks, setTracks] = useState(null);
  const [error, setError] = useState('');
  const seq = useRef(0);
  // The "all" chart is only a top 100: a search there looks through every genre.
  const every = genre === 'ALL' && q.trim() !== '';

  useEffect(() => {
    const mine = ++seq.current;
    setTracks(null);
    setError('');
    apiJson(`/api/repliz/music?${new URLSearchParams({ period, genre, every })}`)
      .then((d) => { if (mine === seq.current) setTracks(d.tracks); })
      .catch((e) => {
        if (mine === seq.current) setError(typeof e?.detail === 'string' ? e.detail : 'Could not load the music. Try again.');
      });
  }, [period, genre, every]);
  useEffect(() => setPage(1), [period, genre, q]);

  const found = (tracks || []).filter((t) => matches(t, q));
  return {
    period, setPeriod, genre, setGenre, q, setQ, page, setPage, error, loading: !tracks && !error,
    pages: Math.max(1, Math.ceil(found.length / PAGE_SIZE)),
    shown: found.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE),
  };
}
