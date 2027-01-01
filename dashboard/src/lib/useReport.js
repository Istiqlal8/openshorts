import { useEffect, useRef, useState } from 'react';
import { apiJson } from './api';
import { between, daysOf, shiftDay, today } from './boardDays';

const month = () => daysOf(today().slice(0, 7));
export const PRESETS = [
  { value: '7', label: '7 days', range: () => [shiftDay(today(), -6), today()] },
  { value: '30', label: '30 days', range: () => [shiftDay(today(), -29), today()] },
  { value: 'month', label: 'This month', range: () => [month()[0], month().at(-1)] },
];

// Post counts of the signed-in member, or of everyone when they may see that.
export default function useReport() {
  const [[from, to], setRange] = useState(PRESETS[2].range);
  const [everyone, setEveryone] = useState(false);
  const [account, setAccount] = useState(null);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const seq = useRef(0);

  useEffect(() => {
    if (!from || !to) return; // a date being typed
    const mine = ++seq.current;
    setData(null);
    setError('');
    apiJson(`/api/report?${new URLSearchParams({ ...between(from, to), everyone })}`)
      .then((d) => { if (mine === seq.current) setData(d); })
      .catch((e) => {
        if (mine === seq.current) setError(typeof e?.detail === 'string' ? e.detail : 'Could not load the report.');
      });
  }, [from, to, everyone]);

  const showEveryone = (on) => { setAccount(null); setEveryone(on); };
  return { from, to, setRange, everyone, showEveryone, account, setAccount, data, error };
}
