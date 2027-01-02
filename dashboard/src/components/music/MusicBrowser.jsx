import React, { useEffect, useRef, useState } from 'react';
import { Bookmark, ChevronLeft, ChevronRight, Loader2, Pause, Play } from 'lucide-react';
import { formatTime } from '../../lib/trackTime';
import useMusicBrowser from '../../lib/useMusicBrowser';
import { GENRES, PERIODS } from '../../lib/useTrendingMusic';
import SegmentedControl from '../ui/SegmentedControl';
import { Cover, Names } from './TrackParts';

const VIEWS = [{ value: 'trending', label: 'Trending' }, { value: 'saved', label: 'Saved' }];
const ICON_BUTTON = 'btn-quiet px-2 py-2 shrink-0 disabled:opacity-40';

function Filter({ label, value, onChange, options }) {
  return (
    <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)} className="input-field cursor-pointer">
      {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
    </select>
  );
}

function Pager({ m }) {
  if (m.pages <= 1) return null;
  return (
    <div className="flex items-center justify-between">
      <button type="button" aria-label="previous" disabled={m.page <= 1} onClick={() => m.setPage(m.page - 1)} className={ICON_BUTTON}><ChevronLeft size={16} /></button>
      <span className="readout">{m.page} / {m.pages}</span>
      <button type="button" aria-label="next" disabled={m.page >= m.pages} onClick={() => m.setPage(m.page + 1)} className={ICON_BUTTON}><ChevronRight size={16} /></button>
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

function Row({ track, playing, onPlay, saved, onSave, onPick }) {
  const body = (
    <>
      <Cover src={track.thumbnail} />
      <Names track={track} />
      <span className="readout shrink-0">{formatTime(track.duration)}</span>
    </>
  );
  return (
    <div className="flex items-center gap-2 py-2">
      <button type="button" aria-label={playing ? 'pause' : 'play'} disabled={!track.url} onClick={onPlay} className={ICON_BUTTON}>
        {playing ? <Pause size={14} /> : <Play size={14} />}
      </button>
      {onPick
        ? <button type="button" onClick={onPick} className="flex-1 min-w-0 flex items-center gap-2 hover:bg-paper3 rounded">{body}</button>
        : <div className="flex-1 min-w-0 flex items-center gap-2">{body}</div>}
      <button type="button" aria-label="save" aria-pressed={saved} onClick={onSave} className={ICON_BUTTON}>
        <Bookmark size={14} className={saved ? 'text-brass' : ''} fill={saved ? 'currentColor' : 'none'} />
      </button>
    </div>
  );
}

/** Search, play and save TikTok tracks; with `onPick`, a click on one chooses it. */
export default function MusicBrowser({ start, pageSize, onPick }) {
  const m = useMusicBrowser(start, pageSize);
  const { playing, toggle } = usePreview();
  const t = m.trending;
  return (
    <div className="space-y-3">
      <SegmentedControl options={VIEWS} value={m.view} onChange={m.setView} size="sm" columns={2} />
      <input type="search" aria-label="search music" placeholder="search…" value={m.q} onChange={(e) => m.setQ(e.target.value)} className="input-field" />
      {m.view === 'trending' && (
        <div className="grid grid-cols-2 gap-3">
          <Filter label="period" value={t.period} onChange={t.setPeriod} options={PERIODS} />
          <Filter label="genre" value={t.genre} onChange={t.setGenre} options={GENRES} />
        </div>
      )}
      {m.error && <p className="text-xs text-danger">{m.error}</p>}
      {m.loading && <Loader2 size={16} className="animate-spin text-muted mx-auto" />}
      {!m.loading && !m.error && m.shown.length === 0 && <p className="text-xs text-muted lowercase">no music found</p>}
      <div className="divide-y divide-rule">
        {m.shown.map((track) => (
          <Row key={track.id} track={track} playing={playing === track.id} onPlay={() => toggle(track)}
            saved={m.saved.has(track.id)} onSave={() => m.saved.toggle(track)} onPick={onPick && (() => onPick(track))} />
        ))}
      </div>
      <Pager m={m} />
    </div>
  );
}
