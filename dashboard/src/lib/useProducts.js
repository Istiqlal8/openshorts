import { useState, useEffect, useRef } from 'react';
import { apiJson } from './api';
import { errorText } from '../components/ProductPicker';

export const PRODUCT_PAGE = 24;

// The team's product library, paged on the server. `allMatching` means every
// product under the current search, sent to the server as the search itself.
export default function useProducts() {
  const [q, setQ] = useState('');
  const [offset, setOffset] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(() => new Set());
  const [allMatching, setAllMatching] = useState(false);
  const seq = useRef(0);

  const load = async () => {
    const mine = ++seq.current;
    try {
      const d = await apiJson(`/api/products?${new URLSearchParams({ q, offset, limit: PRODUCT_PAGE })}`);
      if (mine === seq.current) { setData(d); setError(''); }
    } catch (e) {
      if (mine === seq.current) setError(errorText(e));
    }
  };

  useEffect(() => {
    const id = setTimeout(load, 250);
    return () => clearTimeout(id);
  }, [q, offset]);
  useEffect(() => { setOffset(0); clearSelection(); }, [q]);

  function clearSelection() { setSelected(new Set()); setAllMatching(false); }
  const toggle = (id) => {
    setAllMatching(false);
    setSelected((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  };
  const togglePage = (ids) => {
    setAllMatching(false);
    setSelected((s) => {
      const n = new Set(s);
      const all = ids.every((id) => n.has(id));
      ids.forEach((id) => (all ? n.delete(id) : n.add(id)));
      return n;
    });
  };
  const deleteSelected = async () => {
    const body = allMatching ? { all_matching: true, q } : { ids: [...selected] };
    try {
      await apiJson('/api/products/bulk-delete', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
      });
    } catch (e) {
      setError(errorText(e));
    }
    clearSelection();
    setOffset(0);
    await load();
  };

  return {
    q, setQ, offset, setOffset, data, error, setError, reload: load, selected, allMatching,
    setAllMatching, toggle, togglePage, clearSelection, deleteSelected,
  };
}
