import React, { useEffect, useState } from 'react';
import { Loader2, Download } from 'lucide-react';
import { getApiUrl } from '../config';
import { apiJson } from '../lib/api';
import Modal from './ui/Modal';
import SegmentedControl from './ui/SegmentedControl';
import ProductPicker from './ProductPicker';

// Attach a product video from the team library to one clip. The clip file is
// untouched: posting and Schedule Week publish the combined file the server
// renders from the clip's current version.

const LAYOUTS = [
  { value: 'end', label: 'at the end' },
  { value: 'stack', label: 'top / bottom' },
];

function setClipProduct(jobId, clipIndex, productId, layout) {
  return apiJson('/api/clip/product', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ job_id: jobId, clip_index: clipIndex, product_id: productId, layout }),
  });
}

export default function ProductModal({ isOpen, onClose, jobId, clipIndex, current, onChange }) {
  const [productId, setProductId] = useState(current?.id || null);
  const [layout, setLayout] = useState(current?.layout || 'end');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [preview, setPreview] = useState(null);

  useEffect(() => {
    if (!isOpen) return;
    setProductId(current?.id || null);
    setLayout(current?.layout || 'end');
    setError(null);
    setPreview(null);
  }, [isOpen]);

  const apply = async (id) => {
    setBusy(true);
    setError(null);
    try {
      const res = await setClipProduct(jobId, clipIndex, id, layout);
      onChange(res.product);
      setPreview(res.product ? getApiUrl(res.video_url) : null);
    } catch (e) {
      setError(e?.detail || e?.message || 'Something went wrong.');
    } finally {
      setBusy(false);
    }
  };

  const footer = (
    <div className="flex gap-2 w-full">
      {current && (
        <button onClick={() => apply(null)} disabled={busy} className="btn-quiet flex-1 py-2 text-sm">
          remove
        </button>
      )}
      <button onClick={() => apply(productId)} disabled={busy || !productId}
        className="btn-primary flex-1 py-2 text-sm">
        {busy ? <Loader2 size={16} className="animate-spin" /> : 'combine'}
      </button>
    </div>
  );

  return (
    <Modal isOpen={isOpen} onClose={onClose} eyebrow="PRODUCT" title="product video" size="lg" footer={footer}>
      <div className="space-y-4">
        <ProductPicker selectedId={productId} onSelect={setProductId} />
        <SegmentedControl options={LAYOUTS} value={layout} onChange={setLayout} size="sm" />
        {error && <p className="text-xs text-danger">{error}</p>}
        {preview && (
          <div className="space-y-2">
            <video src={preview} controls playsInline className="w-full max-h-[50vh] rounded-input bg-black" />
            <a href={preview} download className="btn-quiet w-full py-2 text-sm flex items-center justify-center gap-2">
              <Download size={14} /> download
            </a>
          </div>
        )}
      </div>
    </Modal>
  );
}
