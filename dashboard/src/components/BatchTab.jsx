import React, { useState, useEffect, useRef } from 'react';
import { Loader2, Download, FolderOpen, X, CheckCircle2, AlertTriangle, Clock } from 'lucide-react';
import { apiFetch, apiJson } from '../lib/api';
import { groqHeader } from '../lib/groqKey';
import ProductChoice from './ProductChoice';
import { productFields } from '../lib/productLibrary';
import { downloadZip } from '../lib/downloadZip';
import { cancelJob, confirmCancel } from '../lib/cancelJob';

// Batch: paste many links, each becomes its own job in the server queue
// (MAX_CONCURRENT_JOBS decides how many run at once; the rest wait in order).
// The list comes from the server (/api/team/jobs: the signed-in member's jobs),
// so it follows the person to any laptop. Only links still being sent, or that
// failed to send, live in this tab.
const POLL_MS = 10000;
const FINAL = ['completed', 'failed', 'error', 'cancelled'];
const isRunning = (item) => !!item.jobId && !FINAL.includes(item.status) && !item.error;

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

async function submitLink(url, { autoHook, clips, product }) {
  const res = await apiFetch('/api/process', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...groqHeader() },
    body: JSON.stringify({
      url, acknowledged: true, output_format: 'auto',
      auto_hook: autoHook ? '1' : '0',
      auto_hook_style: autoHook ? (localStorage.getItem('os_auto_hook_style_v2') || 'pill') : null,
      // Blank = the AI decides from the video's length (about 6 for a long one).
      target_clips: clips || null,
      ...productFields(product),
    }),
  });
  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try { detail = JSON.parse(text).detail || text; } catch { /* not JSON */ }
    throw new Error(String(detail).slice(0, 200));
  }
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

// Server rows merged with what this tab already knows; finished jobs are not polled again.
async function refreshJobs(known) {
  const { jobs } = await apiJson('/api/team/jobs');
  const byId = new Map(known.map((i) => [i.jobId, i]));
  return Promise.all(jobs.map((j) => {
    const prev = byId.get(j.job_id) || { jobId: j.job_id, url: j.source || j.job_id };
    return FINAL.includes(prev.status) ? prev : pollItem(prev);
  }));
}

function StatusLabel({ item }) {
  if (item.error) return <span className="text-danger flex items-center gap-1"><AlertTriangle size={13} /> {item.error}</span>;
  if (!item.jobId) return <span className="text-muted flex items-center gap-1"><Loader2 size={13} className="animate-spin" /> sending</span>;
  if (item.status === 'completed') return <span className="text-brass flex items-center gap-1"><CheckCircle2 size={13} /> {item.clips ?? 0} clips</span>;
  if (item.status === 'failed') return <span className="text-danger flex items-center gap-1"><AlertTriangle size={13} /> failed</span>;
  if (item.status === 'queued') return <span className="text-muted flex items-center gap-1"><Clock size={13} /> queued{item.position ? ` #${item.position}` : ''}</span>;
  return <span className="text-ink2 flex items-center gap-1"><Loader2 size={13} className="animate-spin" /> processing</span>;
}

function BatchRow({ item, onOpen, onRemove, onCancel }) {
  const [zipping, setZipping] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const cancel = async () => {
    if (!confirmCancel()) return;
    setCancelling(true);
    await onCancel([item.jobId]);
    setCancelling(false);
  };
  const zip = async () => {
    setZipping(true);
    try { await downloadZip(item.jobId); } catch (e) { alert(`Download failed: ${e.message}`); }
    setZipping(false);
  };
  const done = item.status === 'completed';
  const running = isRunning(item);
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
        {running && (
          <button onClick={cancel} disabled={cancelling} className="btn-ghost px-3 py-1.5 text-xs">
            {cancelling ? <Loader2 size={14} className="animate-spin" /> : <X size={14} />} cancel
          </button>
        )}
        {item.error && !item.jobId && (
          <button onClick={() => onRemove(item.url)} className="btn-ghost px-2 py-1.5 text-xs" title="Remove">
            <X size={14} />
          </button>
        )}
      </div>
    </li>
  );
}

function useBatchJobs() {
  const [jobs, setJobs] = useState([]);
  const [pending, setPending] = useState([]);
  const [loadError, setLoadError] = useState('');
  const jobsRef = useRef(jobs);

  const refresh = async () => {
    try {
      const next = await refreshJobs(jobsRef.current);
      jobsRef.current = next;
      setJobs(next);
      setLoadError('');
    } catch (e) {
      setLoadError(e?.detail || 'Could not load your jobs.');
    }
  };

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, POLL_MS);
    return () => clearInterval(id);
  }, []);

  const submit = async (links, options) => {
    setPending((p) => [...links.map((url) => ({ url, status: 'submitting' })), ...p]);
    for (const url of links) {
      try {
        await submitLink(url, options);
        setPending((p) => p.filter((i) => i.url !== url));
      } catch (e) {
        setPending((p) => p.map((i) => (i.url === url ? { ...i, error: e.message || 'submit failed' } : i)));
      }
    }
    await refresh();
  };
  const cancel = async (ids) => {
    try {
      for (const id of ids) {
        // One that ended meanwhile (409) must not stop the rest.
        await cancelJob(id).catch((e) => { if (![404, 409].includes(e?.status)) throw e; });
      }
    } catch (e) {
      alert(e?.detail || 'Could not cancel. Try again.');
    }
    await refresh();
  };
  const remove = (url) => setPending((p) => p.filter((i) => i.url !== url));
  return { items: [...pending, ...jobs], loadError, submit, remove, cancel };
}

function BatchForm({ knownUrls, onSubmit }) {
  const [text, setText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [autoHook, setAutoHook] = useState(() => {
    try { return localStorage.getItem('os_auto_hook') !== '0'; } catch { return true; }
  });
  const [product, setProduct] = useState(null);
  const [clips, setClips] = useState(() => {
    try { return localStorage.getItem('os_batch_clips') || ''; } catch { return ''; }
  });
  const links = parseLinks(text, knownUrls);
  const changeClips = (value) => {
    setClips(value);
    try { localStorage.setItem('os_batch_clips', value); } catch { /* private mode */ }
  };
  const submit = async () => {
    setSubmitting(true);
    setText('');
    await onSubmit(links, { autoHook, clips, product });
    setSubmitting(false);
  };
  return (
    <>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={6}
        placeholder={'https://youtube.com/watch?v=...\nhttps://youtube.com/watch?v=...'}
        className="input-field w-full text-sm font-mono" />
      <ProductChoice value={product} onChange={setProduct} />
      <div className="flex flex-wrap items-center justify-between gap-3 mt-3">
        <label className="flex items-center gap-2 text-xs text-ink2 cursor-pointer select-none">
          <input type="checkbox" checked={autoHook} onChange={(e) => setAutoHook(e.target.checked)}
            className="w-4 h-4 shrink-0 accent-[var(--color-accent)] cursor-pointer" />
          Hook
        </label>
        <label className="flex items-center gap-2 text-xs text-ink2">
          Clips
          <input type="number" min="1" max="100" step="1" value={clips} placeholder="auto"
            onChange={(e) => changeClips(e.target.value)} className="input-field w-20 py-1 text-sm" />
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
  const { items, loadError, submit, remove, cancel } = useBatchJobs();
  const runningIds = items.filter(isRunning).map((i) => i.jobId);
  const activeUrls = items.filter((i) => !FINAL.includes(i.status) && !i.error).map((i) => i.url);
  return (
    <div className="max-w-3xl mx-auto">
      <p className="eyebrow mb-1.5">BATCH</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">many links</h1>
      <BatchForm knownUrls={activeUrls} onSubmit={submit} />
      {loadError && <p className="text-danger text-sm mt-4">{loadError}</p>}
      {items.length > 0 && (
        <div className="mt-8">
          <div className="flex items-center justify-between gap-3 mb-3">
            <p className="readout">{items.length} jobs</p>
            {runningIds.length > 1 && (
              <button onClick={() => confirmCancel(runningIds.length) && cancel(runningIds)} className="btn-ghost px-3 py-1.5 text-xs">
                <X size={14} /> cancel all
              </button>
            )}
          </div>
          <ul className="space-y-2">
            {items.map((item) => <BatchRow key={item.jobId || item.url} item={item} onOpen={onOpenJob} onRemove={remove} onCancel={cancel} />)}
          </ul>
        </div>
      )}
    </div>
  );
}
