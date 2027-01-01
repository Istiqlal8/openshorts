import React, { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { fromLocal, toLocal } from '../../lib/boardDays';
import { editPost } from '../../lib/schedulePosts';
import { zoneLabel } from '../../lib/timezone';
import Modal from '../ui/Modal';

export default function EditPostModal({ post, onClose, onSaved }) {
  const [at, setAt] = useState(() => toLocal(post.at));
  const [text, setText] = useState(post.text);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const save = async () => {
    setBusy(true);
    try {
      await editPost(post.id, { at: fromLocal(at), ...(text !== post.text && { text }) });
      onSaved();
    } catch (e) {
      setError(typeof e?.detail === 'string' ? e.detail : 'Could not save. Try again.');
      setBusy(false);
    }
  };

  return (
    <Modal isOpen onClose={onClose} title="edit post" eyebrow={post.account} footer={(
      <button onClick={save} disabled={busy || !at} className="btn-primary w-full">
        {busy && <Loader2 size={14} className="animate-spin" />} save
      </button>
    )}>
      <label className="block text-xs text-ink2 mb-4">
        Time ({zoneLabel()})
        <input type="datetime-local" value={at} min={toLocal(Date.now())} onChange={(e) => setAt(e.target.value)} className="input-field mt-1.5 [color-scheme:dark]" />
      </label>
      <label className="block text-xs text-ink2">
        Caption
        <textarea value={text} onChange={(e) => setText(e.target.value)} rows={6} className="input-field resize-none mt-1.5" />
      </label>
      {error && <p className="text-danger text-sm mt-3">{error}</p>}
    </Modal>
  );
}
