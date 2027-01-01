import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import useReport from '../lib/useReport';
import { daysBetween } from '../lib/boardDays';
import { KINDS, count, perAccount, perDay, perReason, totals } from '../lib/reportTotals';
import AccountStats from './report/AccountStats';
import AccountTable from './report/AccountTable';
import DayColumns from './report/DayColumns';
import Figure from './report/Figure';
import ReportFilters from './report/ReportFilters';

function Failures({ rows }) {
  if (rows.length === 0) return null;
  return (
    <section className="card p-4">
      <h2 className="text-sm text-ink mb-3">Why posts failed</h2>
      <ul className="space-y-2 text-sm">
        {rows.map((f) => (
          <li key={f.reason} className="flex gap-3">
            <span className="w-10 shrink-0 text-right tabular-nums text-danger">{count(f.n)}</span>
            <span className="min-w-0 break-words text-ink2">{f.reason}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Report({ r }) {
  const [kind, setKind] = useState('published');
  const rows = perAccount(r.data);
  const picked = rows.find((a) => a.id === r.account);
  const mine = (list) => (picked ? list.filter((x) => x.account === picked.id) : list);
  const counts = mine(r.data.counts);
  const sum = totals(counts);
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-3">
        {KINDS.map(([k, label]) => (
          <Figure key={k} label={label} value={count(sum[k])} picked={k === kind} onPick={() => setKind(k)} />
        ))}
      </div>
      <section className="card p-4">
        <DayColumns title={`${KINDS.find(([k]) => k === kind)[1]} per day${picked ? ` · ${picked.name}` : ''}`}
          rows={perDay(counts, kind, daysBetween(r.from, r.to))} />
      </section>
      <AccountTable rows={rows} picked={r.account} onPick={r.setAccount} />
      {picked && <AccountStats account={picked} everyone={r.everyone} />}
      <Failures rows={perReason(mine(r.data.failures))} />
    </div>
  );
}

// Report: what went out, and how the accounts do.
export default function ReportTab() {
  const r = useReport();
  const [seesAll, setSeesAll] = useState(false);
  useEffect(() => { if (r.data) setSeesAll(r.data.seesAll); }, [r.data]);
  return (
    <>
      <p className="eyebrow mb-1.5">REPORT</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">report</h1>
      <ReportFilters r={r} seesAll={seesAll} />
      {r.error && <p className="text-danger text-sm">{r.error}</p>}
      {!r.data && !r.error && <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>}
      {r.data && <Report r={r} />}
    </>
  );
}
