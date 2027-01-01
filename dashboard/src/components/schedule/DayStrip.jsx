import React, { useEffect, useRef } from 'react';
import { today, weekday } from '../../lib/boardDays';

const tone = (day, picked, shown) => {
  if (day === picked) return 'border-brass bg-paper3 text-ink';
  return shown.includes(day) ? 'border-rule bg-paper2 text-ink' : 'border-transparent text-muted hover:bg-paper2';
};

/** The month, one tile per day: how many posts, and a dot when one failed. */
export default function DayStrip({ days, shown, day, byDay, onPick }) {
  const picked = useRef(null);
  useEffect(() => { picked.current?.scrollIntoView({ inline: 'center', block: 'nearest' }); }, [day]);
  return (
    <div className="flex gap-1 overflow-x-auto custom-scrollbar pb-3 mb-4 border-b border-rule">
      {days.map((d) => {
        const posts = byDay[d] || [];
        return (
          <button key={d} ref={d === day ? picked : null} onClick={() => onPick(d)} aria-pressed={d === day}
            className={`relative shrink-0 w-12 py-1.5 rounded-input border text-center ${tone(d, day, shown)}`}>
            <span className={`block text-[10px] ${d === today() ? 'text-brass' : ''}`}>{weekday(d)}</span>
            <span className="block text-base leading-tight">{Number(d.slice(8))}</span>
            <span className="block text-[10px] h-3.5">{posts.length || ''}</span>
            {posts.some((p) => p.status === 'error') && (
              <span className="absolute top-1 right-1 w-1.5 h-1.5 rounded-full bg-danger" title="Failed posts" />
            )}
          </button>
        );
      })}
    </div>
  );
}
