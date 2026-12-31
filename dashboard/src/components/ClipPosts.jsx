import React from 'react';
import { Calendar, Check } from 'lucide-react';
import { NETWORKS } from '../lib/networks';
import { formatPostTime } from '../lib/postTime';

// Where a clip was already sent, on its card.
export default function ClipPosts({ posts }) {
  if (!posts?.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5 mb-2">
      {posts.map((p) => {
        const waiting = new Date(p.at) > new Date();
        return (
          <span key={p.id} className="badge-ok">
            {waiting ? <Calendar size={12} /> : <Check size={12} />}
            {waiting ? 'scheduled' : 'sent'} · {NETWORKS[p.platform]} · {formatPostTime(p.at)}
          </span>
        );
      })}
    </div>
  );
}
