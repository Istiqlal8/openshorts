import React, { useEffect, useRef, useState } from 'react';
import { Loader2, Plus, Trash2, Check } from 'lucide-react';
import { getApiUrl } from '../config';
import { apiJson, apiFetch } from '../lib/api';

// The team's shared product-video library (/api/products): pick one, add one,
// delete one. Selection is lifted to the parent.

export function errorText(e) {
  return e?.detail || e?.message || 'Something went wrong.';
}

export async function uploadProduct(file) {
  const form = new FormData();
  form.append('name', file.name.replace(/\.[^.]+$/, ''));
  form.append('file', file);
  const res = await apiFetch('/api/products', { method: 'POST', body: form });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `Upload failed (${res.status})`);
  return body;
}

function ProductTile({ product, selected, onSelect, onDelete }) {
  return (
    <div className={`relative rounded-input border overflow-hidden cursor-pointer ${selected ? 'border-brass' : 'border-rule hover:border-rule2'}`}
      onClick={() => onSelect(product.id)}>
      <video src={getApiUrl(product.video_url)} preload="metadata" muted playsInline
        className="w-full aspect-[9/16] object-cover bg-paper3" />
      <div className="px-2 py-1.5 text-[11px] text-ink2 truncate">{product.name}</div>
      {selected && <Check size={16} className="absolute top-1.5 left-1.5 text-brass bg-paper rounded-full p-0.5" />}
      <button aria-label="delete product" onClick={(e) => { e.stopPropagation(); onDelete(product); }}
        className="absolute top-1.5 right-1.5 p-1 rounded-full bg-paper/80 text-muted hover:text-danger">
        <Trash2 size={12} />
      </button>
    </div>
  );
}

export default function ProductPicker({ selectedId, onSelect }) {
  const [products, setProducts] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const fileRef = useRef(null);

  const load = () => apiJson('/api/products')
    .then((d) => setProducts(d.products || []))
    .catch((e) => { setProducts([]); setError(errorText(e)); });
  useEffect(() => { load(); }, []);

  const onFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const row = await uploadProduct(file);
      await load();
      onSelect(row.id);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setUploading(false);
    }
  };

  const onDelete = async (product) => {
    if (!window.confirm(`Delete "${product.name}" for the whole team?`)) return;
    try {
      await apiJson(`/api/products/${product.id}`, { method: 'DELETE' });
      if (selectedId === product.id) onSelect(null);
      await load();
    } catch (err) {
      setError(errorText(err));
    }
  };

  return (
    <div className="space-y-2">
      <div className="grid grid-cols-3 sm:grid-cols-4 gap-2 max-h-[45vh] overflow-y-auto">
        <button onClick={() => fileRef.current?.click()} disabled={uploading}
          className="aspect-[9/16] rounded-input border border-dashed border-rule flex flex-col items-center justify-center gap-1 text-[11px] lowercase text-muted hover:text-brass hover:border-rule2">
          {uploading ? <Loader2 size={18} className="animate-spin text-brass" /> : <Plus size={18} />}
          {uploading ? 'uploading…' : 'add video'}
        </button>
        {products === null && <Loader2 size={18} className="animate-spin text-muted m-auto" />}
        {(products || []).map((p) => (
          <ProductTile key={p.id} product={p} selected={selectedId === p.id}
            onSelect={onSelect} onDelete={onDelete} />
        ))}
      </div>
      <input ref={fileRef} type="file" accept="video/*" className="hidden" onChange={onFile} />
      {error && <p className="text-xs text-danger">{error}</p>}
    </div>
  );
}
