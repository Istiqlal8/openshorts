import React, { useState } from 'react';
import { Loader2, Download, FolderOpen, CheckCircle2, AlertTriangle, Clock } from 'lucide-react';
import { downloadZip } from './BatchTab';

export const CHECKBOX = 'w-4 h-4 shrink-0 accent-[var(--color-accent)] cursor-pointer disabled:cursor-default disabled:opacity-30';

function StatusLabel({ job }) {
  if (job.status === 'completed') return <span className="text-brass flex items-center gap-1"><CheckCircle2 size={13} /> {job.clips ?? 0} clips</span>;
  if (job.status === 'queued') return <span className="text-muted flex items-center gap-1"><Clock size={13} /> queued</span>;
  if (job.status === 'processing') return <span className="text-ink2 flex items-center gap-1"><Loader2 size={13} className="animate-spin" /> processing</span>;
  return <span className="text-danger flex items-center gap-1"><AlertTriangle size={13} /> failed</span>;
}

const fmtDate = (sec) => (sec ? new Date(sec * 1000).toLocaleString(undefined, {
  day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit',
}) : '');

export default function ResultsRow({ job, checked, onToggle, onOpen }) {
  const [zipping, setZipping] = useState(false);
  const done = job.status === 'completed';
  const zip = async () => {
    setZipping(true);
    try { await downloadZip(job.job_id); } catch (e) { alert(`Download failed: ${e.message}`); }
    setZipping(false);
  };
  return (
    <li className="card p-3 flex items-center gap-3">
      <input type="checkbox" checked={checked} disabled={!done} onChange={() => onToggle(job.job_id)}
        className={CHECKBOX} aria-label="Select" />
      <div className="min-w-0 flex-1">
        <p className="text-sm text-ink truncate" title={job.source || job.title}>{job.title || job.source || job.job_id}</p>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-xs mt-0.5">
          <StatusLabel job={job} />
          <span className="text-muted truncate">{job.email || '—'}</span>
          <span className="readout">{fmtDate(job.created_at)}</span>
        </div>
      </div>
      {done && (
        <div className="flex items-center gap-2 shrink-0">
          <button onClick={zip} disabled={zipping} className="btn-ghost px-3 py-1.5 text-xs">
            {zipping ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />} zip
          </button>
          <button onClick={() => onOpen(job.job_id)} className="btn-ghost px-3 py-1.5 text-xs">
            <FolderOpen size={14} /> open
          </button>
        </div>
      )}
    </li>
  );
}
