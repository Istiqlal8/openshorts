import { useState, useEffect, useMemo, useRef } from 'react';
import { apiJson } from './api';
import { dayOf, rangeOf, shiftMonth, today } from './boardDays';
import { confirmDelete, deletePosts, retryPost } from './schedulePosts';

const groupByDay = (posts) => posts.reduce((days, p) => {
  const key = dayOf(p.at);
  return { ...days, [key]: [...(days[key] || []), p] };
}, {});

// One month of posts by day: the signed-in member's, or everyone's.
// onAccess(bool): whether they may open everyone's.
export default function useBoard(everyone, onAccess) {
  const [day, setDay] = useState(today);
  const [posts, setPosts] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState(null); // null: not selecting
  const seq = useRef(0);
  const month = day.slice(0, 7);

  const load = async () => {
    const mine = ++seq.current;
    try {
      const d = await apiJson(`/api/repliz/calendar?${new URLSearchParams({ ...rangeOf(month), everyone })}`);
      if (mine !== seq.current) return;
      setError('');
      setPosts(d.posts);
      onAccess(d.seesAll);
    } catch (e) {
      if (mine === seq.current) setError(e?.detail || 'Could not load the schedule.');
    }
  };
  useEffect(() => { setPosts(null); setSelected(null); load(); }, [month, everyone]);

  const byDay = useMemo(() => groupByDay(posts || []), [posts]);
  const goMonth = (by) => {
    const next = shiftMonth(month, by);
    setDay(today().startsWith(next) ? today() : `${next}-01`);
  };

  const toggle = (ids) => setSelected((s) => {
    const n = new Set(s);
    const all = ids.every((id) => n.has(id));
    ids.forEach((id) => (all ? n.delete(id) : n.add(id)));
    return n;
  });

  const run = async (act) => { // act returns what went wrong, or ''
    setBusy(true);
    const failed = await act();
    await load();
    if (failed) setError(failed);
    setBusy(false);
  };
  const remove = async (ids) => {
    if (!confirmDelete(ids)) return;
    await run(() => deletePosts(ids));
    setSelected(null);
  };
  const retry = (id) => run(() => retryPost(id).then(() => '', (e) => e?.detail || 'Could not retry. Try again.'));

  return { everyone, day, setDay, month, goMonth, posts, byDay, error, busy, reload: load, selected, setSelected, toggle, remove, retry };
}
