import { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, Loader2, Music, Pause, Play, X } from 'lucide-react';
import { formatTime } from '../lib/trackTime';
import useTrendingMusic, { GENRES, PERIODS } from '../lib/useTrendingMusic';

const DEFAULT_VOLUME = 20; // under the speaker of the clip

const asMusic = ({ id, name, artist, thumbnail }) => ({
  id, name: name || '', artist: artist || '', thumbnail: thumbnail || '', volume: DEFAULT_VOLUME,
});

function Cover({ src }) {
  return src
    ? <img src={src} alt="" referrerPolicy="no-referrer" className="w-9 h-9 rounded object-cover shrink-0" />
    : <span className="w-9 h-9 rounded bg-paper3 flex items-center justify-center shrink-0"><Music size={14} /></span>;
}

function Names({ track }) {
  return (
    <span className="flex-1 min-w-0 text-left">
      <span className="block text-xs text-ink truncate">{track.name}</span>
      <span className="block text-xs text-muted truncate">{track.artist}</span>
    </span>
  );
}

function Filter({ label, value, onChange, options }) {
  return (
    <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)} className="input-field cursor-pointer">
      {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
    </select>
  );
}

function Pager({ m }) {
  return (
    <div className="flex items-center justify-between">
      <button type="button" aria-label="previous" disabled={m.page <= 1} onClick={() => m.setPage(m.page - 1)} className="btn-quiet px-2 py-2 disabled:opacity-40"><ChevronLeft size={16} /></button>
      <span className="readout">{m.page} / {m.pages}</span>
      <button type="button" aria-label="next" disabled={m.page >= m.pages} onClick={() => m.setPage(m.page + 1)} className="btn-quiet px-2 py-2 disabled:opacity-40"><ChevronRight size={16} /></button>
    </div>
  );
}

/** Plays one track at a time, until the list closes. */
function usePreview() {
  const audio = useRef(null);
  const [playing, setPlaying] = useState(null);
  useEffect(() => () => audio.current?.pause(), []);
  const toggle = (track) => {
    audio.current?.pause();
    if (playing === track.id) { setPlaying(null); return; }
    const player = new Audio(track.url);
    audio.current = player;
    const stopped = () => setPlaying((id) => (audio.current === player ? null : id));
    player.onended = stopped;
    player.play().catch(stopped);
    setPlaying(track.id);
  };
  return { playing, toggle };
}

function TrackList({ onPick }) {
  const m = useTrendingMusic();
  const { playing, toggle } = usePreview();
  return (
    <div className="mt-3 space-y-3">
      <input type="search" aria-label="search music" placeholder="search…" value={m.q} onChange={(e) => m.setQ(e.target.value)} className="input-field" />
      <div className="grid grid-cols-2 gap-3">
        <Filter label="period" value={m.period} onChange={m.setPeriod} options={PERIODS} />
        <Filter label="genre" value={m.genre} onChange={m.setGenre} options={GENRES} />
      </div>
      {m.error && <p className="text-xs text-danger">{m.error}</p>}
      {m.loading && <Loader2 size={16} className="animate-spin text-muted mx-auto" />}
      {!m.loading && !m.error && m.shown.length === 0 && <p className="text-xs text-muted lowercase">no music found</p>}
      <div className="divide-y divide-rule">
        {m.shown.map((t) => (
          <div key={t.id} className="flex items-center gap-2 py-2">
            <button type="button" aria-label={playing === t.id ? 'pause' : 'play'} disabled={!t.url} onClick={() => toggle(t)} className="btn-quiet px-2 py-2 shrink-0 disabled:opacity-40">
              {playing === t.id ? <Pause size={14} /> : <Play size={14} />}
            </button>
            <button type="button" onClick={() => onPick(asMusic(t))} className="flex-1 min-w-0 flex items-center gap-2 hover:bg-paper3 rounded">
              <Cover src={t.thumbnail} />
              <Names track={t} />
              <span className="readout shrink-0">{formatTime(t.duration)}</span>
            </button>
          </div>
        ))}
      </div>
      {m.pages > 1 && <Pager m={m} />}
    </div>
  );
}

function Picked({ music, onChange, disabled }) {
  return (
    <>
      <div className="flex items-center gap-2">
        <Cover src={music.thumbnail} />
        <Names track={music} />
        <button type="button" aria-label="remove music" disabled={disabled} onClick={() => onChange(null)} className="btn-quiet px-2 py-2"><X size={14} /></button>
      </div>
      <label className="mt-3 flex items-center gap-3 text-xs text-muted lowercase">
        volume
        <input type="range" min="0" max="100" step="5" value={music.volume} disabled={disabled} onChange={(e) => onChange({ ...music, volume: Number(e.target.value) })} className="flex-1 accent-brass" />
        <span className="readout w-10 text-right">{music.volume}%</span>
      </label>
    </>
  );
}

/** The TikTok track a post goes out with; `value` null means none. */
export default function MusicPicker({ value, onChange, disabled }) {
  const [open, setOpen] = useState(false);
  const pick = (music) => { onChange(music); setOpen(false); };
  return (
    <div className="p-3 bg-paper rounded-input border border-rule">
      {value ? <Picked music={value} onChange={onChange} disabled={disabled} /> : (
        <button type="button" aria-expanded={open} disabled={disabled} onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 text-sm text-ink2 lowercase">
          <Music size={16} className={open ? 'text-brass' : 'text-muted'} /> tiktok music
        </button>
      )}
      {open && !value && !disabled && <TrackList onPick={pick} />}
    </div>
  );
}
