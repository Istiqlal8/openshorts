import React, { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { NETWORKS } from '../../lib/networks';
import { KINDS, count } from '../../lib/reportTotals';

const PAGE = 20;

function Row({ a, picked, onPick }) {
  return (
    <tr className={`border-t border-rule ${picked ? 'bg-paper3' : ''}`}>
      <td className="p-3">
        <button onClick={onPick} aria-pressed={picked} className="text-left max-w-full hover:text-brass">
          <span className="block text-sm text-ink truncate">{a.name}</span>
          <span className="block text-xs text-muted truncate">{NETWORKS[a.platform] || a.platform}{a.owner && ` · ${a.owner}`}</span>
        </button>
      </td>
      {KINDS.map(([k]) => (
        <td key={k} className={`p-3 text-right text-sm tabular-nums ${k === 'failed' && a[k] > 0 ? 'text-danger' : 'text-ink2'}`}>{count(a[k])}</td>
      ))}
    </tr>
  );
}

export default function AccountTable({ rows, picked, onPick }) {
  const [page, setPage] = useState(0);
  useEffect(() => setPage(0), [rows.length]);
  const pages = Math.ceil(rows.length / PAGE);
  return (
    <div className="card overflow-x-auto">
      <table className="w-full">
        <thead>
          <tr className="text-xs text-muted">
            <th className="p-3 text-left font-normal">Account</th>
            {KINDS.map(([k, label]) => <th key={k} className="p-3 text-right font-normal">{label}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.slice(page * PAGE, (page + 1) * PAGE).map((a) => (
            <Row key={a.id} a={a} picked={a.id === picked} onPick={() => onPick(a.id === picked ? null : a.id)} />
          ))}
        </tbody>
      </table>
      {pages > 1 && (
        <div className="flex items-center justify-end gap-2 p-3 border-t border-rule text-xs">
          <span className="readout">{page + 1} / {pages}</span>
          <button onClick={() => setPage(page - 1)} disabled={page === 0} aria-label="Previous page" className="btn-ghost px-2 py-1.5"><ChevronLeft size={14} /></button>
          <button onClick={() => setPage(page + 1)} disabled={page + 1 >= pages} aria-label="Next page" className="btn-ghost px-2 py-1.5"><ChevronRight size={14} /></button>
        </div>
      )}
    </div>
  );
}
