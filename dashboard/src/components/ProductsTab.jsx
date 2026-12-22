import React, { useRef, useState } from 'react';
import { Loader2, Plus, Trash2, Search, ChevronLeft, ChevronRight, Pencil, Mic } from 'lucide-react';
import { getApiUrl } from '../config';
import useProducts, { PRODUCT_PAGE } from '../lib/useProducts';
import { uploadProduct, errorText } from '../lib/productLibrary';
import { CHECKBOX } from '../lib/checkbox';
import ProductEditModal from './ProductEditModal';

// Products: the team's shared product videos, the ones a clip can be combined with.
function UploadButton({ p }) {
  const ref = useRef(null);
  const [progress, setProgress] = useState(null);
  const onFiles = async (e) => {
    const files = [...(e.target.files || [])];
    e.target.value = '';
    for (let i = 0; i < files.length; i += 1) {
      setProgress(`${i + 1}/${files.length}`);
      try { await uploadProduct(files[i]); } catch (err) { p.setError(`${files[i].name}: ${errorText(err)}`); }
    }
    setProgress(null);
    p.reload();
  };
  return (
    <>
      <button onClick={() => ref.current?.click()} disabled={!!progress} className="btn-primary shrink-0">
        {progress ? <Loader2 size={16} className="animate-spin" /> : <Plus size={16} />} {progress || 'Upload'}
      </button>
      <input ref={ref} type="file" accept="video/*" multiple className="hidden" onChange={onFiles} />
    </>
  );
}

function SelectionBar({ p, pageIds }) {
  const [busy, setBusy] = useState(false);
  const total = p.data?.total || 0;
  const n = p.allMatching ? total : p.selected.size;
  const pageAll = pageIds.length > 0 && pageIds.every((id) => p.selected.has(id));
  const remove = async () => {
    if (!window.confirm(`Delete ${n} product video${n === 1 ? '' : 's'} for the whole team?`)) return;
    setBusy(true);
    await p.deleteSelected();
    setBusy(false);
  };
  return (
    <div className="flex flex-wrap items-center gap-3 mb-3 text-xs">
      <label className="flex items-center gap-2 text-ink2 cursor-pointer select-none">
        <input type="checkbox" checked={pageAll || p.allMatching} disabled={pageIds.length === 0}
          onChange={() => p.togglePage(pageIds)} className={CHECKBOX} />
        {n > 0 ? `${n} selected` : 'Select page'}
      </label>
      {pageAll && !p.allMatching && total > pageIds.length && (
        <button onClick={() => p.setAllMatching(true)} className="text-brass underline">Select all {total}</button>
      )}
      {n > 0 && (
        <>
          <button onClick={remove} disabled={busy} className="btn-ghost px-3 py-1.5 text-xs text-danger">
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />} delete {n}
          </button>
          <button onClick={p.clearSelection} className="text-muted underline">Clear</button>
        </>
      )}
    </div>
  );
}

function ProductCard({ product, checked, onToggle, onEdit }) {
  const date = new Date(product.created_at * 1000).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
  return (
    <div className={`card p-0 overflow-hidden relative ${checked ? 'border-brass' : ''}`}>
      <video src={getApiUrl(product.video_url)} preload="metadata" controls playsInline
        className="w-full aspect-[9/16] object-cover bg-paper3" />
      <input type="checkbox" checked={checked} onChange={() => onToggle(product.id)}
        className={`${CHECKBOX} absolute top-2 left-2`} aria-label="Select" />
      <div className="px-2.5 py-2">
        <div className="flex items-center gap-1.5">
          <p className="text-xs text-ink truncate flex-1" title={product.name}>{product.name}</p>
          {product.script && <Mic size={12} className="text-brass shrink-0" aria-label="voice-over" />}
          <button onClick={() => onEdit(product)} className="text-muted hover:text-brass shrink-0" aria-label="Edit">
            <Pencil size={12} />
          </button>
        </div>
        <p className="readout truncate">{Math.round(product.duration)}s · {date}</p>
        <p className="text-[11px] text-muted truncate">{product.added_by || '—'}</p>
      </div>
    </div>
  );
}

function Pager({ p }) {
  const total = p.data?.total || 0;
  if (total <= PRODUCT_PAGE) return null;
  const end = Math.min(total, p.offset + PRODUCT_PAGE);
  return (
    <div className="flex items-center justify-end gap-2 mt-4 text-xs">
      <span className="readout">{p.offset + 1}–{end} of {total}</span>
      <button onClick={() => p.setOffset(Math.max(0, p.offset - PRODUCT_PAGE))} disabled={p.offset === 0}
        className="btn-ghost px-2 py-1.5"><ChevronLeft size={14} /></button>
      <button onClick={() => p.setOffset(p.offset + PRODUCT_PAGE)} disabled={end >= total}
        className="btn-ghost px-2 py-1.5"><ChevronRight size={14} /></button>
    </div>
  );
}

export default function ProductsTab() {
  const p = useProducts();
  const [editing, setEditing] = useState(null);
  const products = p.data?.products || [];
  const pageIds = products.map((x) => x.id);
  return (
    <div className="max-w-5xl mx-auto">
      <p className="eyebrow mb-1.5">PRODUCTS</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">product videos</h1>
      <div className="flex flex-wrap items-center gap-2 mb-4">
        <div className="relative flex-1 min-w-[12rem]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
          <input value={p.q} onChange={(e) => p.setQ(e.target.value)} placeholder="Search"
            className="input-field w-full text-sm pl-8" />
        </div>
        <UploadButton p={p} />
      </div>
      {p.error && <p className="text-danger text-sm mb-4">{p.error}</p>}
      {!p.data && !p.error && <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>}
      {p.data && (
        <>
          <SelectionBar p={p} pageIds={pageIds} />
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
            {products.map((x) => (
              <ProductCard key={x.id} product={x} checked={p.allMatching || p.selected.has(x.id)}
                onToggle={p.toggle} onEdit={setEditing} />
            ))}
          </div>
          <Pager p={p} />
        </>
      )}
      <ProductEditModal product={editing} onClose={() => setEditing(null)} onSaved={p.reload} />
    </div>
  );
}
