import React, { useState } from 'react';
import ScheduleBoard from './schedule/ScheduleBoard';
import ScheduleList from './schedule/ScheduleList';
import SegmentedControl from './ui/SegmentedControl';

const VIEWS = [{ value: 'board', label: 'Board' }, { value: 'list', label: 'List' }];

// Schedule: the signed-in member's own posts in Repliz.
export default function ScheduleTab() {
  const [view, setView] = useState('board');
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3 mb-6">
        <div>
          <p className="eyebrow mb-1.5">SCHEDULE</p>
          <h1 className="font-display lowercase text-2xl text-ink">my schedule</h1>
        </div>
        <div className="w-52"><SegmentedControl options={VIEWS} value={view} onChange={setView} size="sm" /></div>
      </div>
      {view === 'board' ? <ScheduleBoard /> : <ScheduleList />}
    </>
  );
}
