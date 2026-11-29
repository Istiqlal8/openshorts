import React, { useState, useEffect } from 'react';
import { Loader2, UserPlus, X } from 'lucide-react';
import { apiJson } from '../lib/api';

// Team: the people Cloudflare Access lets in. Any member can invite or remove
// another; an invitee signs in with a one-time PIN sent to that email.
function useTeam() {
  const [team, setTeam] = useState(null);
  const [error, setError] = useState('');
  const run = async (call) => {
    setError('');
    try {
      const d = await call();
      setTeam((t) => ({ ...t, ...d }));
      return true;
    } catch (e) {
      setError(e?.detail || 'Something went wrong. Please try again.');
      return false;
    }
  };
  useEffect(() => { run(() => apiJson('/api/team')); }, []);
  const invite = (email) => run(() => apiJson('/api/team/invite', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email }),
  }));
  const remove = (email) => run(() => apiJson(`/api/team/members/${encodeURIComponent(email)}`, { method: 'DELETE' }));
  return { team, error, invite, remove };
}

function InviteForm({ onInvite }) {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState('');
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    if (await onInvite(email.trim())) { setSent(email.trim()); setEmail(''); }
    setBusy(false);
  };
  return (
    <form onSubmit={submit}>
      <div className="flex gap-2">
        <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
          placeholder="name@example.com" className="input-field flex-1 text-sm" />
        <button type="submit" disabled={busy || !email} className="btn-primary shrink-0">
          {busy ? <Loader2 size={16} className="animate-spin" /> : <UserPlus size={16} />} Invite
        </button>
      </div>
      {sent && (
        <p className="text-xs text-muted mt-2">
          {sent} can sign in at {window.location.origin} with a code sent to that email.
        </p>
      )}
    </form>
  );
}

function MemberRow({ email, isMe, onRemove }) {
  const [busy, setBusy] = useState(false);
  const remove = async () => {
    if (!window.confirm(`Remove ${email}? They lose access right away.`)) return;
    setBusy(true);
    await onRemove(email);
    setBusy(false);
  };
  return (
    <li className="card p-3 flex items-center justify-between gap-3">
      <span className="text-sm text-ink truncate">{email}{isMe && <span className="readout ml-2">you</span>}</span>
      {!isMe && (
        <button onClick={remove} disabled={busy} className="btn-ghost px-2 py-1.5 text-xs" title="Remove">
          {busy ? <Loader2 size={14} className="animate-spin" /> : <X size={14} />}
        </button>
      )}
    </li>
  );
}

export default function TeamTab() {
  const { team, error, invite, remove } = useTeam();
  if (!team && !error) return <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>;
  return (
    <div className="max-w-3xl mx-auto">
      <p className="eyebrow mb-1.5">TEAM</p>
      <h1 className="font-display lowercase text-2xl text-ink mb-6">team</h1>
      {error && <p className="text-danger text-sm mb-4">{error}</p>}
      {team?.enabled === false && <p className="text-muted text-sm">Team login is off on this server.</p>}
      {team?.enabled && (
        <>
          <InviteForm onInvite={invite} />
          <p className="readout mt-8 mb-3">{team.members.length} / {team.max} members</p>
          <ul className="space-y-2">
            {team.members.map((m) => <MemberRow key={m} email={m} isMe={m === team.me} onRemove={remove} />)}
          </ul>
        </>
      )}
    </div>
  );
}
