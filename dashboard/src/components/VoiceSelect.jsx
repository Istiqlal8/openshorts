import React, { useEffect, useState } from 'react';
import { Volume2, Check, Loader2 } from 'lucide-react';
import { apiJson } from '../lib/api';

// The member's Gemini voice (AI Shorts, Translate, product voice-overs).
// Saved in their account, so it needs the team login with member keys on.
export default function VoiceSelect() {
  const [voices, setVoices] = useState(null);
  const [voice, setVoice] = useState('');
  const [state, setState] = useState('');

  useEffect(() => {
    Promise.all([apiJson('/api/tts/voices'), apiJson('/api/me/keys')])
      .then(([v, keys]) => {
        if (!keys.enabled) return;
        setVoices(v.voices || []);
        setVoice(v.current || 'Kore');
      })
      .catch(() => {});
  }, []);
  if (!voices) return null;

  const change = async (name) => {
    setVoice(name);
    setState('saving');
    try {
      await apiJson('/api/me/keys', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tts_voice: name }),
      });
      setState('saved');
    } catch {
      setState('error');
    }
  };

  return (
    <div className="card p-4 sm:p-6 mb-8 animate-fade">
      <div className="flex items-center gap-3 mb-4">
        <div className="p-2 bg-paper3 rounded-input text-brass"><Volume2 size={18} /></div>
        <h2 className="font-display lowercase text-lg text-ink">Voice</h2>
        {state === 'saving' && <Loader2 size={14} className="animate-spin text-muted" />}
        {state === 'saved' && <Check size={14} className="text-ok" />}
      </div>
      <select value={voice} onChange={(e) => change(e.target.value)} className="input-field">
        {['female', 'male'].map((g) => (
          <optgroup key={g} label={g}>
            {voices.filter((v) => v.labels.gender === g).map((v) => (
              <option key={v.voice_id} value={v.voice_id}>{v.name} · {v.labels.description}</option>
            ))}
          </optgroup>
        ))}
      </select>
      {state === 'error' && <p className="mt-2 text-xs text-danger">Could not save the voice. Try again.</p>}
    </div>
  );
}
