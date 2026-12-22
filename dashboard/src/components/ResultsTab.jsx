import React, { useState } from 'react';
import { Loader2, Download, RotateCcw, Search, ChevronLeft, ChevronRight } from 'lucide-react';
import useTeamResults, { PAGE_SIZE } from '../lib/useTeamResults';
import ResultsRow from './ResultsRow';
import { CHECKBOX } from '../lib/checkbox';
import { downloadZip } from '../lib/downloadZip';

// Results: every job anyone on the team has run, newest first.
function Toolbar({ r }) {
  return (
    <div className="flex flex-wrap items-center gap-2 mb-4">
      <div className="relative flex-1 min-w-[12rem]">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
        <input value={r.q} onChange={(e) => r.setQ(e.target.value)} placeholder="Search"
          className="input-field w-full text-sm pl-8" />
      </div>
      <select value={r.member} onChange={(e) => r.setMember(e.target.value)} className="input-field text-sm w-auto">
        <option value="">Everyone</option>
        {(r.data?.members || []).map((m) => <option key={m} value={m}>{m}</option>)}
      </select>
      <button onClick={r.reload} className="btn-ghost px-3 py-2 text-xs" title="Refresh"><RotateCcw size={14} /></button>
    </div>
  );
}

function SelectionBar({ r, pageIds }) {
  const [zipping, setZipping] = useState(null);
  const n = r.selected.size;
  const pageAll = pageIds.length > 0 && pageIds.every((id) => r.selected.has(id));
  const zipAll = async () => {
    const ids = [...r.selected];
    for (let i = 0; i < ids.length; i += 1) {
      setZipping(`${i + 1}/${ids.length}`);
      try { await downloadZip(ids[i]); } catch (e) { alert(`Download failed: ${e.message}`); break; }
    }
    setZipping(null);
  };
  return (
    <div className="flex flex-wrap items-center gap-3 mb-3 text-xs">
      <label className="flex items-center gap-2 text-ink2 cursor-pointer select-none">
        <input type="checkbox" checked={pageAll} disabled={pageIds.length === 0}
          onChange={() => r.togglePage(pageIds)} className={CHECKBOX} />
        {n > 0 ? `${n} selected` : 'Select page'}
      </label>
      {pageAll && <button onClick={r.selectAllMatching} className="text-brass underline">Select all finished</button>}
      {n > 0 && (
        <>
          <button onClick={zipAll} disabled={!!zipping} className="btn-ghost px-3 py-1.5 text-xs">
            {zipping ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />} {zipping || `zip ${n}`}
          </button>
          <button onClick={r.clearSelection} className="text-muted underline">Clear</button>
        </>
      )}
    </div>
  );
}

function Pager({ r }) {
  const total = r.data?.total || 0;
  if (total <= PAGE_SIZE) return null;
  const end = Math.min(total, r.offset + PAGE_SIZE);
  return (
    <div className="flex items-center justify-end gap-2 mt-4 text-xs">
      <span className="readout">{r.offset + 1}–{end} of {total}</span>
      <button onClick={() => r.setOffset(Math.max(0, r.offset - PAGE_SIZE))} disabled={r.offset === 0}
        className="btn-ghost px-2 py-1.5"><ChevronLeft size={14} /></button>
      <button onClick={() => r.setOffset(r.offset + PAGE_SIZE)} disabled={end >= total}
        className="btn-ghost px-2 py-1.5"><ChevronRight size={14} /></button>
    </div>
  );
}

export default function ResultsTab({ onOpenJob }) {
  const r = useTeamResults();
  const jobs = r.data?.jobs || [];
  const pageIds = jobs.filter((j) => j.status === 'completed').map((j) => j.job_id);
  return (
    <div className="max-w-4xl mx-auto">
      <p className="eyebrow mb-1.5">RESULTS</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">team results</h1>
      <Toolbar r={r} />
      {r.error && <p className="text-danger text-sm mb-4">{r.error}</p>}
      {!r.data && !r.error && <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>}
      {r.data && (
        <>
          <p className="readout mb-3">{r.data.total} jobs</p>
          <SelectionBar r={r} pageIds={pageIds} />
          <ul className="space-y-2">
            {jobs.map((j) => (
              <ResultsRow key={j.job_id} job={j} checked={r.selected.has(j.job_id)} onToggle={r.toggle} onOpen={onOpenJob} />
            ))}
          </ul>
          <Pager r={r} />
        </>
      )}
    </div>
  );
}
