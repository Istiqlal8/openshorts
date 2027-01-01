import React from 'react';
import { ExternalLink, Pencil, RotateCcw, Trash2 } from 'lucide-react';
import { clockOf } from '../../lib/boardDays';
import { CHECKBOX } from '../../lib/checkbox';
import { NETWORKS } from '../../lib/networks';
import { zoneLabel } from '../../lib/timezone';
import LazyVideo from './LazyVideo';

const STATUS = {
  pending: ['badge-warn', 'Scheduled'], process: ['badge-brass', 'Publishing'],
  success: ['badge-ok', 'Published'], error: ['badge-danger', 'Failed'],
};
const ACTION = 'btn-ghost px-2 py-1.5 text-xs';

export const isRemovable = (post) => post.status === 'pending' || post.status === 'error';

function Account({ post }) {
  return (
    <div className="flex items-center gap-2">
      {post.picture
        ? <img src={post.picture} alt="" referrerPolicy="no-referrer" className="w-7 h-7 rounded-full object-cover bg-paper3 shrink-0" />
        : <span className="w-7 h-7 rounded-full bg-paper3 grid place-items-center text-xs text-ink2 shrink-0">{post.account.charAt(0)}</span>}
      <div className="min-w-0">
        <p className="text-xs text-ink truncate">{post.account}</p>
        <p className="text-[11px] text-muted truncate">{NETWORKS[post.platform] || post.platform}{post.owner && ` · ${post.owner}`}</p>
      </div>
    </div>
  );
}

function Actions({ post, b, onEdit }) {
  return (
    <div className="flex items-center gap-1.5">
      {post.url && (
        <a href={post.url} target="_blank" rel="noopener noreferrer" className={ACTION}><ExternalLink size={13} /> open</a>
      )}
      {!b.everyone && isRemovable(post) && (
        <>
          <button onClick={() => onEdit(post)} disabled={b.busy} className={ACTION}><Pencil size={13} /> edit</button>
          {post.status === 'error' && (
            <button onClick={() => b.retry(post.id)} disabled={b.busy} className={ACTION}><RotateCcw size={13} /> retry</button>
          )}
          <button onClick={() => b.remove([post.id])} disabled={b.busy} className={`${ACTION} ml-auto`} aria-label="Delete"><Trash2 size={13} /></button>
        </>
      )}
    </div>
  );
}

export default function PostCard({ post, b, onEdit }) {
  const [badge, label] = STATUS[post.status] || ['badge-brass', post.status];
  return (
    <article className="card p-3 space-y-2.5">
      <div className="flex items-center gap-2">
        {b.selected && isRemovable(post) && (
          <input type="checkbox" checked={b.selected.has(post.id)} onChange={() => b.toggle([post.id])} className={CHECKBOX} aria-label="Select" />
        )}
        <span className="text-sm text-ink">{clockOf(post.at)} <span className="text-xs text-muted">{zoneLabel()}</span></span>
        <span className={`${badge} ml-auto`}>{label}</span>
      </div>
      <Account post={post} />
      <LazyVideo src={post.video} poster={post.thumbnail} />
      <p className="text-xs text-ink2 line-clamp-3 break-words" title={post.text}>{post.text}</p>
      {post.error && <p className="text-xs text-danger break-words rounded-input border border-danger/40 p-2">{post.error}</p>}
      <Actions post={post} b={b} onEdit={onEdit} />
    </article>
  );
}
