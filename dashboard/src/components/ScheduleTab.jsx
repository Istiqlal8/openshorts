import React from 'react';
import { Loader2, RotateCcw, ChevronLeft, ChevronRight, ExternalLink, X } from 'lucide-react';
import useSchedule from '../lib/useSchedule';
import { NETWORKS } from '../lib/networks';
import { CHECKBOX } from '../lib/checkbox';
import { formatPostTime } from '../lib/postTime';

const TABS = [['pending', 'Scheduled'], ['success', 'Published'], ['error', 'Failed']];

// Schedule: the signed-in member's own posts in Repliz.
function PostRow({ post, waiting, s }) {
  return (
    <li className="card p-3 flex items-center gap-3">
      {waiting && (
        <input type="checkbox" checked={s.selected.has(post.id)} onChange={() => s.toggle([post.id])}
          className={CHECKBOX} aria-label="Select" />
      )}
      <video src={post.video} poster={post.thumbnail || undefined} preload="metadata" muted playsInline
        className="w-12 aspect-[9/16] object-cover rounded-input bg-black shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="text-sm text-ink">{formatPostTime(post.at)}</p>
        <p className="text-xs text-ink2 truncate">{NETWORKS[post.platform] || post.platform} · {post.account}</p>
        <p className="text-xs text-muted truncate" title={post.text}>{post.text}</p>
        {post.error && <p className="text-xs text-danger break-words">{post.error}</p>}
      </div>
      {post.url && (
        <a href={post.url} target="_blank" rel="noopener noreferrer" className="btn-ghost px-3 py-1.5 text-xs shrink-0">
          <ExternalLink size={14} /> open
        </a>
      )}
      {waiting && (
        <button onClick={() => s.cancel([post.id])} disabled={s.busy} className="btn-ghost px-3 py-1.5 text-xs shrink-0">
          <X size={14} /> cancel
        </button>
      )}
    </li>
  );
}

function SelectionBar({ s, ids }) {
  const n = s.selected.size;
  return (
    <div className="flex items-center gap-3 mb-3 text-xs">
      <label className="flex items-center gap-2 text-ink2 cursor-pointer select-none">
        <input type="checkbox" checked={ids.every((id) => s.selected.has(id))} onChange={() => s.toggle(ids)} className={CHECKBOX} />
        {n > 0 ? `${n} selected` : 'Select page'}
      </label>
      {n > 0 && (
        <button onClick={() => s.cancel([...s.selected])} disabled={s.busy} className="btn-ghost px-3 py-1.5 text-xs">
          {s.busy ? <Loader2 size={14} className="animate-spin" /> : <X size={14} />} cancel {n}
        </button>
      )}
    </div>
  );
}

function Pager({ s }) {
  if (s.data.pages <= 1) return null;
  return (
    <div className="flex items-center justify-end gap-2 mt-4 text-xs">
      <span className="readout">{s.page} / {s.data.pages}</span>
      <button onClick={() => s.setPage(s.page - 1)} disabled={s.page <= 1} className="btn-ghost px-2 py-1.5"><ChevronLeft size={14} /></button>
      <button onClick={() => s.setPage(s.page + 1)} disabled={s.page >= s.data.pages} className="btn-ghost px-2 py-1.5"><ChevronRight size={14} /></button>
    </div>
  );
}

export default function ScheduleTab() {
  const s = useSchedule();
  const posts = s.data?.posts || [];
  const waiting = s.status === 'pending';
  return (
    <div className="max-w-4xl mx-auto">
      <p className="eyebrow mb-1.5">SCHEDULE</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">my schedule</h1>
      <div className="flex flex-wrap items-center gap-2 mb-4">
        {TABS.map(([id, label]) => (
          <button key={id} onClick={() => s.show(id)} aria-pressed={s.status === id}
            className={`${s.status === id ? 'btn-primary' : 'btn-ghost'} px-3 py-1.5 text-xs`}>{label}</button>
        ))}
        <button onClick={s.reload} className="btn-ghost px-3 py-2 text-xs ml-auto" title="Refresh"><RotateCcw size={14} /></button>
      </div>
      {s.error && <p className="text-danger text-sm mb-4">{s.error}</p>}
      {!s.data && !s.error && <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>}
      {s.data && (
        <>
          {waiting && posts.length > 0 && <SelectionBar s={s} ids={posts.map((p) => p.id)} />}
          <ul className="space-y-2">
            {posts.map((p) => <PostRow key={p.id} post={p} waiting={waiting} s={s} />)}
          </ul>
          {posts.length === 0 && <p className="text-muted text-sm">No posts.</p>}
          <Pager s={s} />
        </>
      )}
    </div>
  );
}
