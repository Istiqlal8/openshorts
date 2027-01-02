import React, { useState } from 'react';
import { Music, X } from 'lucide-react';
import MusicBrowser from './music/MusicBrowser';
import { Cover, Names } from './music/TrackParts';

const DEFAULT_VOLUME = 20; // under the speaker of the clip

const asMusic = ({ id, name, artist, thumbnail }) => ({
  id, name: name || '', artist: artist || '', thumbnail: thumbnail || '', volume: DEFAULT_VOLUME,
});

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
  const pick = (track) => { onChange(asMusic(track)); setOpen(false); };
  return (
    <div className="p-3 bg-paper rounded-input border border-rule">
      {value ? <Picked music={value} onChange={onChange} disabled={disabled} /> : (
        <button type="button" aria-expanded={open} disabled={disabled} onClick={() => setOpen(!open)} className="w-full flex items-center gap-2 text-sm text-ink2 lowercase">
          <Music size={16} className={open ? 'text-brass' : 'text-muted'} /> tiktok music
        </button>
      )}
      {open && !value && !disabled && <div className="mt-3"><MusicBrowser start="saved" pageSize={6} onPick={pick} /></div>}
    </div>
  );
}
