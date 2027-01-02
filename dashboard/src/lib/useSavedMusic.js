import { useEffect, useState } from 'react';
import { apiJson } from './api';

const PATH = '/api/music/saved';
const errorText = (e) => (typeof e?.detail === 'string' ? e.detail : 'Could not reach your saved music. Try again.');

// The signed-in member's saved tracks; `tracks` is null until they are known.
export default function useSavedMusic() {
  const [tracks, setTracks] = useState(null);
  const [error, setError] = useState('');

  const ask = async (path, options) => {
    try {
      setTracks((await apiJson(path, options)).tracks);
      setError('');
    } catch (e) {
      setError(errorText(e));
    }
  };
  useEffect(() => { ask(PATH); }, []);

  const has = (id) => Boolean(tracks?.some((t) => t.id === id));
  const toggle = (track) => (has(track.id)
    ? ask(`${PATH}/${track.id}`, { method: 'DELETE' })
    : ask(PATH, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(track) }));
  return { tracks, error, has, toggle };
}
