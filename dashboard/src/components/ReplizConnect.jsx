import React, { useEffect, useState } from 'react';
import { Share2, Check, Loader2, Plus } from 'lucide-react';
import { apiJson } from '../lib/api';

const NETWORKS = { tiktok: 'TikTok', instagram: 'Instagram', youtube: 'YouTube' };

// The team's Repliz account. Connected once, its social accounts appear in
// everyone's profile picker. Needs the team login (hidden without it).
export default function ReplizConnect({ onChange }) {
  const [state, setState] = useState(null);
  const [accessKey, setAccessKey] = useState('');
  const [secretKey, setSecretKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const connected = state?.connected;
  // Back from the sign-in tab: show the account that was just added.
  useEffect(() => {
    if (!connected) return undefined;
    const refresh = () => apiJson('/api/repliz').then((s) => {
      setState(s);
      onChange?.();
    }).catch(() => { /* the list stays as it was */ });
    window.addEventListener('focus', refresh);
    return () => window.removeEventListener('focus', refresh);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [connected]);

  useEffect(() => {
    apiJson('/api/repliz').then(setState).catch((e) => {
      // Connected but Repliz refused or is down: keep the card, say why.
      if (![401, 404, 409].includes(e.status)) {
        setState({ connected: false, accounts: [] });
        setError(e.detail || 'Could not reach the server. Try again.');
      }
    });
  }, []);
  if (!state) return null;

  const send = async (options) => {
    setBusy(true);
    setError('');
    try {
      setState(await apiJson('/api/repliz', options));
      setAccessKey('');
      setSecretKey('');
      onChange?.();
    } catch (e) {
      setError(e.detail || 'Could not reach the server. Try again.');
    } finally {
      setBusy(false);
    }
  };

  const connect = (e) => {
    e.preventDefault();
    send({
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ access_key: accessKey, secret_key: secretKey }),
    });
  };

  const addAccount = async (platform) => {
    setError('');
    // Opened before the request, or the browser blocks it as a pop-up.
    const tab = window.open('', '_blank');
    try {
      const { url } = await apiJson('/api/repliz/link', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ platform }),
      });
      if (tab) {
        tab.opener = null;
        tab.location.href = url;
      } else window.location.href = url;
    } catch (e) {
      tab?.close();
      setError(e.detail || 'Could not reach the server. Try again.');
    }
  };

  const disconnect = () => {
    if (window.confirm('Disconnect Repliz for the whole team?')) send({ method: 'DELETE' });
  };

  return (
    <div className="card p-4 sm:p-6 mt-8">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-9 h-9 rounded-input bg-paper3 flex items-center justify-center shrink-0">
          <Share2 size={16} className="text-brass" />
        </div>
        <h2 className="text-base font-medium text-ink lowercase">Repliz</h2>
        {state.connected && <span className="badge-ok"><Check size={12} /> connected</span>}
      </div>
      {state.connected
        ? <Accounts accounts={state.accounts} busy={busy} onAdd={addAccount} onDisconnect={disconnect} />
        : (
          <form onSubmit={connect} className="space-y-3">
            <KeyField id="repliz-access" label="Access Key" value={accessKey} onChange={setAccessKey} />
            <KeyField id="repliz-secret" label="Secret Key" value={secretKey} onChange={setSecretKey} />
            <button type="submit" disabled={busy || !accessKey || !secretKey} className="btn-primary py-2 px-4 text-sm">
              {busy && <Loader2 size={14} className="animate-spin" />} Connect
            </button>
          </form>
        )}
      {error && <p className="mt-3 text-xs text-danger">{error}</p>}
    </div>
  );
}

function KeyField({ id, label, value, onChange }) {
  return (
    <div>
      <label htmlFor={id} className="block text-sm text-muted mb-2">{label}</label>
      <input id={id} type="password" autoComplete="off" value={value}
        onChange={(e) => onChange(e.target.value)} className="input-field" />
    </div>
  );
}

function Accounts({ accounts, busy, onAdd, onDisconnect }) {
  return (
    <>
      <ul className="border-y border-rule divide-y divide-rule mb-4">
        {accounts.map((a) => (
          <li key={a.username} className="flex items-center justify-between py-2.5 text-sm text-ink">
            <span className="truncate">{a.label}</span>
            <span className="readout">{a.connected.map((p) => NETWORKS[p]).join(', ')}</span>
          </li>
        ))}
        {accounts.length === 0 && <li className="py-2.5 text-sm text-muted">No accounts yet.</li>}
      </ul>
      <div className="flex flex-wrap gap-2">
        {Object.entries(NETWORKS).map(([platform, name]) => (
          <button key={platform} onClick={() => onAdd(platform)} disabled={busy} className="btn-quiet py-2 px-4 text-sm">
            <Plus size={14} /> {name}
          </button>
        ))}
        <button onClick={onDisconnect} disabled={busy} className="btn-ghost py-2 px-4 text-sm sm:ml-auto">Disconnect</button>
      </div>
    </>
  );
}
