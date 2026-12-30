import React, { useEffect, useState } from 'react';
import { Loader2, Download, Share2 } from 'lucide-react';
import { getApiUrl } from '../config';
import Modal from './ui/Modal';
import SegmentedControl from './ui/SegmentedControl';
import ProductPicker from './ProductPicker';
import { DEFAULT_LAYOUT, PRODUCT_LAYOUTS as LAYOUTS, setClipProduct } from '../lib/productLibrary';

// Attach a product video from the team library to one clip. The clip file is
// untouched: posting and Schedule Clips publish the combined file the server
// renders from the clip's current version.

export default function ProductModal({ isOpen, onClose, jobId, clipIndex, current, onChange, onPost }) {
  const [productId, setProductId] = useState(current?.id || null);
  const [layout, setLayout] = useState(current?.layout || DEFAULT_LAYOUT);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [preview, setPreview] = useState(null);

  useEffect(() => {
    if (!isOpen) return;
    setProductId(current?.id || null);
    setLayout(current?.layout || DEFAULT_LAYOUT);
    setError(null);
    setPreview(null);
  }, [isOpen]);

  const apply = async (id) => {
    setBusy(true);
    setError(null);
    try {
      const res = await setClipProduct(jobId, clipIndex, id && { id, layout });
      onChange(res.product, res.video_url);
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
            <p className="text-xs text-ok lowercase">saved to the clip</p>
            <div className="flex gap-2">
              <a href={preview} download className="btn-quiet flex-1 py-2 text-sm flex items-center justify-center gap-2">
                <Download size={14} /> download
              </a>
              <button onClick={onPost} className="btn-primary flex-1 py-2 text-sm flex items-center justify-center gap-2">
                <Share2 size={14} /> post
              </button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
