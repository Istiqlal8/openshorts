import React, { useState } from 'react';
import { shortDay } from '../../lib/boardDays';
import { count } from '../../lib/reportTotals';

/** One number per day as columns; the day under the pointer is read out above. */
export default function DayColumns({ title, rows }) {
  const [at, setAt] = useState(null);
  const max = Math.max(...rows.map((r) => r.n), 1);
  const shown = at == null ? null : rows[at];
  return (
    <figure>
      <figcaption className="flex items-baseline justify-between gap-3 mb-3 text-xs text-muted">
        <span>{title}</span>
        <span className="h-4">{shown && <><strong className="text-ink font-semibold">{count(shown.n)}</strong> {shortDay(shown.day)}</>}</span>
      </figcaption>
      <div className="flex gap-2">
        <div className="flex flex-col justify-between h-36 text-[10px] text-muted text-right" aria-hidden="true">
          <span>{count(max)}</span><span>0</span>
        </div>
        <div className="flex-1 min-w-0 flex items-end h-36 border-t border-b border-rule" onPointerLeave={() => setAt(null)}>
          {rows.map((r, i) => (
            <div key={r.day} tabIndex={0} role="img" aria-label={`${shortDay(r.day)}: ${count(r.n)}`}
              onPointerEnter={() => setAt(i)} onFocus={() => setAt(i)} onBlur={() => setAt(null)}
              className="flex-1 h-full px-px flex items-end justify-center outline-none">
              <span className={`block w-full max-w-6 rounded-t bg-brass ${at === i ? 'brightness-125' : ''}`}
                style={{ height: `${(Math.max(r.n, 0) / max) * 100}%` }} />
            </div>
          ))}
        </div>
      </div>
      <div className="flex justify-between pl-8 mt-1.5 text-[10px] text-muted" aria-hidden="true">
        <span>{shortDay(rows[0].day)}</span><span>{shortDay(rows[rows.length - 1].day)}</span>
      </div>
    </figure>
  );
}
