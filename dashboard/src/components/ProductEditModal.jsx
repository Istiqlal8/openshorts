import React, { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { apiJson } from '../lib/api';
import { errorText } from '../lib/productLibrary';
import Modal from './ui/Modal';

const MAX_SCRIPT = 600;

// Name and voice-over script of one product. The script is spoken, with
// subtitles, when the product plays after a clip ("at the end").
export default function ProductEditModal({ product, onClose, onSaved }) {
  const [name, setName] = useState('');
  const [script, setScript] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!product) return;
    setName(product.name || '');
    setScript(product.script || '');
    setError('');
  }, [product]);

  const save = async () => {
    setBusy(true);
    setError('');
    try {
      await apiJson(`/api/products/${product.id}`, {
        method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, script }),
      });
      onSaved();
      onClose();
    } catch (e) {
      setError(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const footer = (
    <button onClick={save} disabled={busy || !name.trim()} className="btn-primary w-full py-2 text-sm">
      {busy ? <Loader2 size={16} className="animate-spin" /> : 'Save'}
    </button>
  );

  return (
    <Modal isOpen={!!product} onClose={onClose} eyebrow="PRODUCT" title="edit product" size="md" footer={footer}>
      <div className="space-y-4">
        <label className="block">
          <span className="eyebrow block mb-1.5">Name</span>
          <input value={name} onChange={(e) => setName(e.target.value)} className="input-field w-full" />
        </label>
        <label className="block">
          <span className="eyebrow block mb-1.5">Voice-over</span>
          <textarea value={script} onChange={(e) => setScript(e.target.value.slice(0, MAX_SCRIPT))} rows={5}
            className="input-field w-full text-sm" />
          <span className="readout">{script.length}/{MAX_SCRIPT}</span>
        </label>
        {error && <p className="text-xs text-danger">{error}</p>}
      </div>
    </Modal>
  );
}
