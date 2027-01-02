import { useEffect, useRef, useState } from 'react';
import { apiJson } from './api';

export const PERIODS = [['1DAY', 'Today'], ['7DAY', '7 days'], ['30DAY', '30 days'], ['90DAY', '90 days']];
export const GENRES = [
  ['ALL', 'All genres'], ['POP', 'Pop'], ['HIP_HOP/RAP', 'Hip hop'], ['R&B/SOUL', 'R&B'], ['ROCK', 'Rock'],
  ['ELECTRONIC', 'Electronic'], ['WORLD_MUSIC', 'World & Islamic'], ['DEVOTIONAL', 'Devotional'],
  ['ARABIC_POP', 'Arabic pop'], ['CHILDHOOD', 'Kids'], ['LO-FI', 'Lo-fi'],
  ['EASY_LISTENING', 'Easy listening'], ['BGM', 'Background'],
];

// TikTok's trending tracks. Repliz sends a whole chart at once; `active` false asks nothing.
export default function useTrendingMusic(active, searching) {
  const [period, setPeriod] = useState('7DAY');
  const [genre, setGenre] = useState('ALL');
  const [tracks, setTracks] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const seq = useRef(0);
  const chart = useRef('');
  // The "all" chart is only a top 100: a search there looks through every genre.
  const every = genre === 'ALL' && searching;

  useEffect(() => {
    if (!active) return;
    const mine = ++seq.current;
    // Widening a search keeps what is already there on screen.
    if (chart.current !== `${period} ${genre}`) setTracks(null);
    chart.current = `${period} ${genre}`;
    setBusy(true);
    setError('');
    apiJson(`/api/repliz/music?${new URLSearchParams({ period, genre, every })}`)
      .then((d) => { if (mine === seq.current) setTracks(d.tracks); })
      .catch((e) => {
        if (mine === seq.current) setError(typeof e?.detail === 'string' ? e.detail : 'Could not load the music. Try again.');
      })
      .finally(() => { if (mine === seq.current) setBusy(false); });
  }, [active, period, genre, every]);

  return { period, setPeriod, genre, setGenre, tracks, error, busy };
}
