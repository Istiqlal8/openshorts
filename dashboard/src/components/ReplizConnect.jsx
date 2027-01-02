import React, { useEffect, useState } from 'react';
import { Share2, Check, Loader2, Plus } from 'lucide-react';
import { apiJson } from '../lib/api';
import { NETWORKS } from '../lib/networks';

// The team's Repliz account, connected once. Each member links their own social
// accounts to it and only sees and posts to those. Needs the team login (hidden without it).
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
        setState({ connected: false, accounts: [], unassigned: [] });
        setError(e.detail || 'Could not reach the server. Try again.');
      }
    });
  }, []);
  if (!state) return null;

  const send = async (options, path = '/api/repliz') => {
    setBusy(true);
    setError('');
    try {
      setState(await apiJson(path, options));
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

  const addAccount = async () => {
    setError('');
    // Opened before the request, or the browser blocks it as a pop-up.
    const tab = window.open('', '_blank');
    try {
      const { url } = await apiJson('/api/repliz/link', { method: 'POST' });
      if (tab) {
        tab.opener = null;
        tab.location.href = url;
      } else window.location.href = url;
    } catch (e) {
      tab?.close();
      setError(e.detail || 'Could not reach the server. Try again.');
    }
  };

  const reconnect = () => send({ method: 'POST' }, '/api/repliz/reconnect');

  const claim = (id) => send({ method: 'POST' }, `/api/repliz/accounts/${id}/claim`);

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
        ? <Accounts state={state} busy={busy} onClaim={claim} onAdd={addAccount} onDisconnect={disconnect} />
        : (
          <form onSubmit={connect} className="space-y-3">
            {state.saved && (
              <button type="button" onClick={reconnect} disabled={busy} className="btn-primary py-2 px-4 text-sm">Reconnect</button>
            )}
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

function Accounts({ state, busy, onClaim, onAdd, onDisconnect }) {
  const { accounts, unassigned } = state;
  return (
    <>
      <ul className="border-y border-rule divide-y divide-rule mb-4">
        {accounts.map((a) => (
          <li key={a.username} className="flex items-center justify-between py-2.5 text-sm text-ink">
            <span className="truncate min-w-0">{a.label}</span>
            <span className="readout">{a.connected.map((p) => NETWORKS[p]).join(', ')}</span>
          </li>
        ))}
        {accounts.length === 0 && <li className="py-2.5 text-sm text-muted">No accounts yet.</li>}
      </ul>
      {unassigned.length > 0 && (
        <>
          <p className="readout mb-2">Unassigned</p>
          <ul className="border-y border-rule divide-y divide-rule mb-4">
            {unassigned.map((a) => (
              <li key={a.id} className="flex items-center justify-between gap-3 py-2.5 text-sm text-ink">
                <span className="truncate min-w-0">{a.label}</span>
                <span className="readout ml-auto">{NETWORKS[a.platform]}</span>
                <button onClick={() => onClaim(a.id)} disabled={busy} className="btn-ghost px-3 py-1.5 text-xs">Mine</button>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="flex flex-wrap gap-2">
        <button onClick={onAdd} disabled={busy} className="btn-primary py-2 px-4 text-sm">
          <Plus size={14} /> Add account
        </button>
        <button onClick={onDisconnect} disabled={busy} className="btn-ghost py-2 px-4 text-sm sm:ml-auto">Disconnect</button>
      </div>
    </>
  );
}
