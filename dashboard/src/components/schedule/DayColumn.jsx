import React from 'react';
import { today, weekday } from '../../lib/boardDays';
import { CHECKBOX } from '../../lib/checkbox';
import PostCard, { isRemovable } from './PostCard';

export default function DayColumn({ day, posts, b, onEdit }) {
  const ids = posts.filter(isRemovable).map((p) => p.id);
  return (
    <section className="w-64 shrink-0">
      <header className="flex items-center gap-3 mb-3">
        <span className={`w-9 h-9 grid place-items-center rounded-input border border-rule text-ink ${day === today() ? 'bg-paper3' : ''}`}>
          {Number(day.slice(8))}
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-sm text-ink">{day === today() ? 'Today' : weekday(day, 'long')}</p>
          <p className="text-xs text-muted">{posts.length} {posts.length === 1 ? 'post' : 'posts'}</p>
        </div>
        {b.selected && ids.length > 0 && (
          <input type="checkbox" checked={ids.every((id) => b.selected.has(id))} onChange={() => b.toggle(ids)}
            className={CHECKBOX} aria-label="Select day" />
        )}
      </header>
      {posts.length === 0 && <div className="h-24 rounded-card border border-dashed border-rule" />}
      <div className="space-y-3">
        {posts.map((p) => <PostCard key={p.id} post={p} b={b} onEdit={onEdit} />)}
      </div>
    </section>
  );
}
