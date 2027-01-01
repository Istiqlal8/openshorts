import { useState, useEffect, useRef } from 'react';
import { apiJson } from './api';
import { confirmDelete, deletePosts } from './schedulePosts';

export const PAGE_SIZE = 20;

// The signed-in member's Repliz posts, or everyone's, under one status, paged on the server.
export default function useSchedule(everyone) {
  const [status, setStatus] = useState('pending');
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(() => new Set());
  const [busy, setBusy] = useState(false);
  const seq = useRef(0);

  const load = async () => {
    const mine = ++seq.current;
    try {
      const d = await apiJson(`/api/repliz/schedule?${new URLSearchParams({ status, page, limit: PAGE_SIZE, everyone })}`);
      if (mine !== seq.current) return;
      setError('');
      if (page > d.pages) setPage(d.pages); // the last page was emptied
      else setData(d);
    } catch (e) {
      if (mine === seq.current) setError(e?.detail || 'Could not load the schedule.');
    }
  };
  useEffect(() => { setSelected(new Set()); load(); }, [status, page]);

  const show = (next) => { setData(null); setPage(1); setStatus(next); };
  const toggle = (ids) => setSelected((s) => {
    const n = new Set(s);
    const all = ids.every((id) => n.has(id));
    ids.forEach((id) => (all ? n.delete(id) : n.add(id)));
    return n;
  });

  const cancel = async (ids) => {
    if (!confirmDelete(ids)) return;
    setBusy(true);
    const failed = await deletePosts(ids);
    setSelected(new Set());
    await load();
    if (failed) setError(failed);
    setBusy(false);
  };

  return { status, show, page, setPage, data, error, reload: load, selected, toggle, cancel, busy };
}
