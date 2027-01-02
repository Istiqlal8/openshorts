import React from 'react';
import { Music } from 'lucide-react';

export function Cover({ src }) {
  return src
    ? <img src={src} alt="" referrerPolicy="no-referrer" className="w-9 h-9 rounded object-cover shrink-0" />
    : <span className="w-9 h-9 rounded bg-paper3 flex items-center justify-center shrink-0"><Music size={14} /></span>;
}

export function Names({ track }) {
  return (
    <span className="flex-1 min-w-0 text-left">
      <span className="block text-xs text-ink truncate">{track.name}</span>
      <span className="block text-xs text-muted truncate">{track.artist}</span>
    </span>
  );
}
