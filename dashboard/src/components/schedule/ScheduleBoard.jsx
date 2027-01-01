import React, { useState } from 'react';
import { Loader2, ChevronLeft, ChevronRight, RotateCcw, Trash2 } from 'lucide-react';
import useBoard from '../../lib/useBoard';
import { daysOf, monthName, today, visibleDays } from '../../lib/boardDays';
import DayStrip from './DayStrip';
import DayColumn from './DayColumn';
import EditPostModal from './EditPostModal';

const ICON = 'btn-ghost px-2 py-1.5';

function Toolbar({ b }) {
  const n = b.selected?.size;
  return (
    <div className="flex flex-wrap items-center gap-2 mb-4 text-xs">
      <h2 className="text-lg text-ink mr-2">{monthName(b.month)}</h2>
      <button onClick={() => b.setDay(today())} className="btn-ghost px-3 py-1.5 text-xs">Today</button>
      <button onClick={() => b.goMonth(-1)} className={ICON} aria-label="Previous month"><ChevronLeft size={14} /></button>
      <button onClick={() => b.goMonth(1)} className={ICON} aria-label="Next month"><ChevronRight size={14} /></button>
      <div className="flex items-center gap-2 ml-auto">
        {n > 0 && (
          <button onClick={() => b.remove([...b.selected])} disabled={b.busy} className="btn-danger px-3 py-1.5 text-xs">
            <Trash2 size={14} /> delete {n}
          </button>
        )}
        {!b.everyone && (
          <button onClick={() => b.setSelected(b.selected ? null : new Set())} className="btn-ghost px-3 py-1.5 text-xs">
            {b.selected ? 'Done' : 'Select'}
          </button>
        )}
        <button onClick={b.reload} className={ICON} aria-label="Refresh"><RotateCcw size={14} /></button>
      </div>
    </div>
  );
}

export default function ScheduleBoard({ everyone, onAccess }) {
  const b = useBoard(everyone, onAccess);
  const [editing, setEditing] = useState(null);
  const days = daysOf(b.month);
  const shown = visibleDays(days, b.day);
  return (
    <>
      <Toolbar b={b} />
      {b.error && <p className="text-danger text-sm mb-4">{b.error}</p>}
      <DayStrip days={days} shown={shown} day={b.day} byDay={b.byDay} onPick={b.setDay} />
      {!b.posts && !b.error && <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>}
      {b.posts && (
        <div className="flex gap-4 overflow-x-auto custom-scrollbar pb-4">
          {shown.map((d) => <DayColumn key={d} day={d} posts={b.byDay[d] || []} b={b} onEdit={setEditing} />)}
        </div>
      )}
      {editing && (
        <EditPostModal post={editing} onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); b.reload(); }} />
      )}
    </>
  );
}
