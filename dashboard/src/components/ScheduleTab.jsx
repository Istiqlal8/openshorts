import React, { useState } from 'react';
import ScheduleBoard from './schedule/ScheduleBoard';
import ScheduleList from './schedule/ScheduleList';
import ScopeToggle from './ui/ScopeToggle';
import SegmentedControl from './ui/SegmentedControl';

const VIEWS = [{ value: 'board', label: 'Board' }, { value: 'list', label: 'List' }];

// Schedule: the signed-in member's posts in Repliz. Some may also look at
// everyone's, without changing them.
export default function ScheduleTab() {
  const [view, setView] = useState('board');
  const [everyone, setEveryone] = useState(false);
  const [seesAll, setSeesAll] = useState(false);
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3 mb-6">
        <div>
          <p className="eyebrow mb-1.5">SCHEDULE</p>
          <h1 className="font-display lowercase text-2xl text-ink">schedule</h1>
        </div>
        <div className="flex flex-wrap gap-3">
          {seesAll && <ScopeToggle everyone={everyone} onChange={setEveryone} />}
          <div className="w-52"><SegmentedControl options={VIEWS} value={view} onChange={setView} size="sm" /></div>
        </div>
      </div>
      {view === 'board' ? <ScheduleBoard everyone={everyone} onAccess={setSeesAll} /> : <ScheduleList key={String(everyone)} everyone={everyone} />}
    </>
  );
}
