import { useState, useEffect, useRef } from 'react';
import { apiJson } from './api';

export const PAGE_SIZE = 50;

function query(params) {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== '' && v != null) qs.set(k, v);
  return `/api/team/results?${qs}`;
}

// Every job the team has run, paged on the server. The selection holds job ids
// and can span pages: "select all" asks the server for every finished job under
// the current filter.
export default function useTeamResults() {
  const [q, setQ] = useState('');
  const [member, setMember] = useState('');
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(() => new Set());
  const seq = useRef(0);

  const load = async () => {
    const mine = ++seq.current;
    try {
      const d = await apiJson(query({ q, member, offset, limit: PAGE_SIZE }));
      if (mine === seq.current) { setData(d); setError(''); }
    } catch (e) {
      if (mine === seq.current) setError(e?.detail || 'Could not load the results.');
    }
  };

  useEffect(() => {
    const id = setTimeout(load, 250);
    return () => clearTimeout(id);
  }, [q, member, offset]);

  // A new filter is a new list: the old page and selection no longer apply.
  useEffect(() => { setOffset(0); clearSelection(); }, [q, member]);

  function clearSelection() { setSelected(new Set()); }

  const toggle = (id) => {
    setSelected((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  };
  const togglePage = (ids) => {
    setSelected((s) => {
      const n = new Set(s);
      const all = ids.every((id) => n.has(id));
      ids.forEach((id) => (all ? n.delete(id) : n.add(id)));
      return n;
    });
  };
  const selectAllMatching = async () => {
    try {
      setSelected(new Set((await apiJson(query({ q, member, ids_only: true }))).ids));
    } catch (e) {
      setError(e?.detail || 'Could not select every job.');
    }
  };

  return {
    q, setQ, member, setMember, offset, setOffset, data, error, reload: load,
    selected, toggle, togglePage, clearSelection, selectAllMatching,
  };
}
