import React from 'react';
import { PRESETS } from '../../lib/useReport';
import SegmentedControl from '../ui/SegmentedControl';

const DATE = 'input-field py-1.5 w-auto text-xs [color-scheme:dark]';
const SCOPES = [{ value: false, label: 'Mine' }, { value: true, label: 'Everyone' }];

export default function ReportFilters({ r, seesAll }) {
  const preset = PRESETS.find((p) => p.range().join() === [r.from, r.to].join())?.value;
  return (
    <div className="flex flex-wrap items-center gap-3 mb-6">
      <div className="w-72">
        <SegmentedControl size="sm" options={PRESETS} value={preset}
          onChange={(v) => r.setRange(PRESETS.find((p) => p.value === v).range())} />
      </div>
      <div className="flex items-center gap-2 text-xs text-muted">
        <input type="date" aria-label="From" value={r.from} max={r.to} onChange={(e) => r.setRange([e.target.value, r.to])} className={DATE} />
        –
        <input type="date" aria-label="To" value={r.to} min={r.from} onChange={(e) => r.setRange([r.from, e.target.value])} className={DATE} />
      </div>
      {seesAll && (
        <div className="w-52 sm:ml-auto">
          <SegmentedControl size="sm" options={SCOPES} value={r.everyone} onChange={r.showEveryone} />
        </div>
      )}
    </div>
  );
}
