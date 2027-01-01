import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { apiJson } from '../../lib/api';
import { count } from '../../lib/reportTotals';
import DayColumns from './DayColumns';
import Figure from './Figure';

const signed = (n) => (n > 0 ? `+${count(n)}` : count(n));

// How the network says this account did over its last 28 to 30 days.
export default function AccountStats({ account, everyone }) {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let live = true;
    setStats(null);
    setError('');
    apiJson(`/api/report/accounts/${account.id}?${new URLSearchParams({ everyone })}`)
      .then((d) => { if (live) setStats(d); })
      .catch((e) => { if (live) setError(e?.detail || 'Could not load the statistics.'); });
    return () => { live = false; };
  }, [account.id, everyone]);

  return (
    <section className="card p-4 space-y-4">
      <h2 className="text-sm text-ink">{account.name} <span className="text-muted">· last 30 days</span></h2>
      {error && <p className="text-danger text-sm">{error}</p>}
      {!stats && !error && <Loader2 className="animate-spin text-brass" />}
      {stats && (
        <>
          <div className="grid grid-cols-3 gap-3">
            <Figure label="Followers" value={count(stats.followers)} />
            <Figure label="New followers" value={signed(stats.gained)} />
            <Figure label={stats.label} value={count(stats.total)} />
          </div>
          {stats.days.length > 0 && <DayColumns title={`${stats.label} per day`} rows={stats.days} />}
        </>
      )}
    </section>
  );
}
