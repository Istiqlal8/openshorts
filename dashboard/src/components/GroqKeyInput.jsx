import React, { useEffect, useState } from 'react';
import { Key, Check } from 'lucide-react';
import { getGroqKey, setGroqKey, GROQ_EVENT } from '../lib/groqKey';

export default function GroqKeyInput() {
  const [key, setKey] = useState(getGroqKey);
  const [saved, setSaved] = useState(getGroqKey);
  useEffect(() => {
    const onChange = () => { setKey(getGroqKey()); setSaved(getGroqKey()); };
    window.addEventListener(GROQ_EVENT, onChange);
    return () => window.removeEventListener(GROQ_EVENT, onChange);
  }, []);
  const save = () => setGroqKey(key.trim());
  return (
    <div className="card p-4 sm:p-6 mb-8 animate-fade">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 bg-paper3 rounded-input text-brass"><Key size={18} /></div>
        <h2 className="font-display lowercase text-lg text-ink">Groq API Key</h2>
      </div>
      <div className="flex flex-col sm:flex-row gap-3">
        <input type="password" value={key} onChange={(e) => setKey(e.target.value)}
          placeholder="server key" className="input-field sm:flex-1 font-mono" />
        <button onClick={save} disabled={key.trim() === saved}
          className={key.trim() === saved ? 'badge-ok px-4 cursor-default' : 'btn-primary'}>
          {key.trim() === saved ? <><Check size={14} /> {saved ? 'Ready' : 'Server key'}</> : 'Save'}
        </button>
      </div>
      <p className="mt-3 text-xs text-muted">
        <a href="https://console.groq.com/keys" target="_blank" rel="noopener noreferrer" className="text-brass underline">console.groq.com/keys</a>
      </p>
    </div>
  );
}
