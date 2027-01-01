import React from 'react';
import { X } from 'lucide-react';

/** Top right: bottom right belongs to UpdateNotice. */
export default function FailedPostsNotice({ posts, onOpen, onClose }) {
  if (posts.length === 0) return null;
  return (
    <div role="alert" className="fixed right-4 top-4 z-50 w-72 card bg-paper2 border-rule2 p-4 shadow-2xl animate-fade">
      <button onClick={onClose} aria-label="Close" className="absolute top-3 right-3 text-muted hover:text-ink">
        <X size={14} />
      </button>
      <p className="eyebrow flex items-center gap-2 mb-1.5">
        <span className="w-1.5 h-1.5 rounded-full bg-danger" /> SCHEDULE
      </p>
      <p className="font-display lowercase text-xl text-ink mb-1.5">
        {posts.length} {posts.length === 1 ? 'post' : 'posts'} failed
      </p>
      <p className="text-xs text-ink2 mb-3 line-clamp-3 break-words">{posts[0].account}{posts[0].error && `: ${posts[0].error}`}</p>
      <button onClick={onOpen} className="btn-primary w-full py-2 text-sm">open schedule</button>
    </div>
  );
}
