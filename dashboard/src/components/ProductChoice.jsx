import React, { useEffect, useState } from 'react';
import { Package } from 'lucide-react';
import { apiJson } from '../lib/api';
import SegmentedControl from './ui/SegmentedControl';
import { PRODUCT_LAYOUTS } from '../lib/productLibrary';

// Pick a team product video before generating: every clip of the job comes
// out combined with it. Renders nothing where the library does not exist.
export default function ProductChoice({ value, onChange }) {
  const [products, setProducts] = useState(null);
  useEffect(() => {
    apiJson('/api/products').then((d) => setProducts(d.products || [])).catch(() => setProducts([]));
  }, []);
  if (!products || products.length === 0) return null;
  const pick = (id) => onChange(id ? { id, layout: value?.layout || 'end' } : null);
  return (
    <div className="mt-4 space-y-2">
      <label className="flex items-center gap-2 text-xs text-ink2">
        <Package size={14} className={value ? 'text-brass' : 'text-muted'} />
        Product
        <select value={value?.id || ''} onChange={(e) => pick(e.target.value)}
          className="input-field py-1 text-sm flex-1 min-w-0">
          <option value="">None</option>
          {products.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
      </label>
      {value && (
        <SegmentedControl options={PRODUCT_LAYOUTS} value={value.layout} size="sm"
          onChange={(layout) => onChange({ ...value, layout })} />
      )}
    </div>
  );
}
