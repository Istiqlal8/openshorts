import React, { useState, useEffect, useRef } from 'react';
import { Loader2, Download, FolderOpen, X, CheckCircle2, AlertTriangle, Clock } from 'lucide-react';
import { apiFetch, apiJson } from '../lib/api';

// Batch: paste many links, each becomes its own job in the server queue
// (MAX_CONCURRENT_JOBS decides how many run at once; the rest wait in order).
// The list lives in this browser only: the server keeps jobs on disk, so any
// job id here can still be polled, zipped and reopened after a restart.
const STORE_KEY = 'os_batch_jobs';
const POLL_MS = 10000;
const FINAL = ['completed', 'failed', 'error'];

function loadItems() {
  let items = [];
  try { items = JSON.parse(localStorage.getItem(STORE_KEY)) || []; } catch { /* corrupt or blocked */ }
  // A reload mid-submit leaves rows that never got a job id.
  return items.map((i) => (i.jobId || i.error ? i : { ...i, error: 'not sent' }));
}

function saveItems(items) {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(items)); } catch { /* private mode */ }
}

function parseLinks(text, known = []) {
  const seen = new Set(known);
  const links = [];
  for (const raw of text.split(/\s+/)) {
    const url = raw.trim();
    if (!/^https?:\/\/\S+$/i.test(url) || seen.has(url)) continue;
    seen.add(url);
    links.push(url);
  }
  return links;
}

async function submitLink(url, autoHook) {
  const res = await apiFetch('/api/process', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      url, acknowledged: true, output_format: 'auto',
      auto_hook: autoHook ? '1' : '0',
      auto_hook_style: autoHook ? (localStorage.getItem('os_auto_hook_style_v2') || 'pill') : null,
    }),
  });
  if (!res.ok) throw new Error((await res.text()).slice(0, 200));
  return (await res.json()).job_id;
}

async function pollItem(item) {
  try {
    const d = await apiJson(`/api/status/${item.jobId}`);
    return {
      ...item,
      status: d.status,
      position: d.queue?.position ?? null,
      clips: d.result?.clips?.length ?? item.clips ?? null,
      lastLog: (d.logs || []).slice(-1)[0] || '',
    };
  } catch (e) {
    return e?.status === 404 ? { ...item, status: 'error', error: 'job not found' } : item;
  }
}

async function downloadZip(jobId) {
  const res = await apiFetch(`/api/jobs/${jobId}/download-all`);
  if (!res.ok) throw new Error(await res.text());
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = `openshorts_clips_${jobId.slice(0, 8)}.zip`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

function StatusLabel({ item }) {
  if (item.error) return <span className="text-danger flex items-center gap-1"><AlertTriangle size={13} /> {item.error}</span>;
  if (item.status === 'completed') return <span className="text-brass flex items-center gap-1"><CheckCircle2 size={13} /> {item.clips ?? 0} clips</span>;
  if (item.status === 'failed') return <span className="text-danger flex items-center gap-1"><AlertTriangle size={13} /> failed</span>;
  if (item.status === 'queued') return <span className="text-muted flex items-center gap-1"><Clock size={13} /> queued{item.position ? ` #${item.position}` : ''}</span>;
  return <span className="text-ink2 flex items-center gap-1"><Loader2 size={13} className="animate-spin" /> processing</span>;
}

function BatchRow({ item, onOpen, onRemove }) {
  const [zipping, setZipping] = useState(false);
  const zip = async () => {
    setZipping(true);
    try { await downloadZip(item.jobId); } catch (e) { alert(`Download failed: ${e.message}`); }
    setZipping(false);
  };
  const done = item.status === 'completed';
  const running = item.jobId && !FINAL.includes(item.status) && !item.error;
  return (
    <li className="card p-3 flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4">
      <div className="min-w-0 flex-1">
        <p className="text-sm text-ink truncate" title={item.url}>{item.url}</p>
        <div className="text-xs mt-0.5"><StatusLabel item={item} /></div>
        {running && item.lastLog && <p className="readout truncate mt-0.5" title={item.lastLog}>{item.lastLog}</p>}
      </div>
      <div className="flex items-center gap-2 shrink-0">
        {done && (
          <>
            <button onClick={zip} disabled={zipping} className="btn-ghost px-3 py-1.5 text-xs">
              {zipping ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />} zip
            </button>
            <button onClick={() => onOpen(item.jobId)} className="btn-ghost px-3 py-1.5 text-xs">
              <FolderOpen size={14} /> open
            </button>
          </>
        )}
        {!running && (
          <button onClick={() => onRemove(item.url)} className="btn-ghost px-2 py-1.5 text-xs" title="Remove">
            <X size={14} />
          </button>
        )}
      </div>
    </li>
  );
}

function useBatchJobs() {
  const [items, setItems] = useState(loadItems);
  const itemsRef = useRef(items);
  const update = (next) => { itemsRef.current = next; setItems(next); saveItems(next); };
  const patch = (url, fields) => update(itemsRef.current.map((i) => (i.url === url ? { ...i, ...fields } : i)));

  useEffect(() => {
    const tick = async () => {
      const live = itemsRef.current.filter((i) => i.jobId && !FINAL.includes(i.status) && !i.error);
      for (const item of live) patch(item.url, await pollItem(item));
    };
    tick();
    const id = setInterval(tick, POLL_MS);
    return () => clearInterval(id);
    // One poller for the tab's life; it reads the list through itemsRef.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const submit = async (links, autoHook) => {
    update([...links.map((url) => ({ url, status: 'submitting' })), ...itemsRef.current]);
    for (const url of links) {
      try {
        patch(url, { jobId: await submitLink(url, autoHook), status: 'queued' });
      } catch (e) {
        patch(url, { error: e.message || 'submit failed' });
      }
    }
  };
  const remove = (url) => update(itemsRef.current.filter((i) => i.url !== url));
  const clearFinished = () => update(itemsRef.current.filter((i) => !(FINAL.includes(i.status) || i.error)));
  return { items, submit, remove, clearFinished };
}

function BatchForm({ knownUrls, onSubmit }) {
  const [text, setText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [autoHook, setAutoHook] = useState(() => {
    try { return localStorage.getItem('os_auto_hook') !== '0'; } catch { return true; }
  });
  const links = parseLinks(text, knownUrls);
  const submit = async () => {
    setSubmitting(true);
    setText('');
    await onSubmit(links, autoHook);
    setSubmitting(false);
  };
  return (
    <>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={6}
        placeholder={'https://youtube.com/watch?v=...\nhttps://youtube.com/watch?v=...'}
        className="input-field w-full text-sm font-mono" />
      <div className="flex flex-wrap items-center justify-between gap-3 mt-3">
        <label className="flex items-center gap-2 text-xs text-ink2 cursor-pointer select-none">
          <input type="checkbox" checked={autoHook} onChange={(e) => setAutoHook(e.target.checked)}
            className="w-4 h-4 shrink-0 accent-[var(--color-accent)] cursor-pointer" />
          Hook
        </label>
        <button onClick={submit} disabled={submitting || links.length === 0} className="btn-primary">
          {submitting ? <Loader2 size={16} className="animate-spin" /> : null}
          Generate {links.length || ''} {links.length === 1 ? 'video' : 'videos'}
        </button>
      </div>
    </>
  );
}

export default function BatchTab({ onOpenJob }) {
  const { items, submit, remove, clearFinished } = useBatchJobs();
  const anyFinished = items.some((i) => FINAL.includes(i.status) || i.error);
  return (
    <div className="max-w-3xl mx-auto">
      <p className="eyebrow mb-1.5">BATCH</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">many links</h1>
      <BatchForm knownUrls={items.map((i) => i.url)} onSubmit={submit} />
      {items.length > 0 && (
        <div className="mt-8">
          <div className="flex items-center justify-between mb-3">
            <p className="readout">{items.length} jobs</p>
            {anyFinished && <button onClick={clearFinished} className="btn-ghost px-3 py-1.5 text-xs">clear finished</button>}
          </div>
          <ul className="space-y-2">
            {items.map((item) => <BatchRow key={item.url} item={item} onOpen={onOpenJob} onRemove={remove} />)}
          </ul>
        </div>
      )}
    </div>
  );
}
