import { useEffect, useRef, useState } from 'react';
import { apiJson } from './api';
import { getGroqKey, setGroqKey, GROQ_EVENT } from './groqKey';

// With the team login on, a member's API keys live in their account on the
// server (/api/me/keys), so they follow the person to any browser. The browser
// copy is only a cache. Keys typed into a browser before this existed move to
// the account of whoever signs in there first; a browser last used by someone
// else is cleared instead, so one member never inherits another's keys.
const OWNER = 'keys_owner_v1';
const NAMES = ['gemini', 'zernio', 'zernio_profile', 'groq'];
const CACHE = { gemini: 'gemini_key', zernio: 'zernioKey_v1', zernio_profile: 'zernioProfile_v1', groq: 'groq_key_v1' };

const full = (v) => Object.fromEntries(NAMES.map((n) => [n, v[n] || '']));
const nonEmpty = (v) => Object.fromEntries(Object.entries(full(v)).filter(([, x]) => x));
const save = (keys) => apiJson('/api/me/keys', {
  method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(keys),
});

export function useGroqKey() {
  const [groq, setGroq] = useState(getGroqKey);
  useEffect(() => {
    const onChange = () => setGroq(getGroqKey());
    window.addEventListener(GROQ_EVENT, onChange);
    return () => window.removeEventListener(GROQ_EVENT, onChange);
  }, []);
  return groq;
}

export default function useMemberKeys(enabled, values, setters) {
  const groq = useGroqKey();
  const current = full({ ...values, groq });
  const ready = useRef(false);
  const last = useRef('');

  const apply = (keys) => {
    const k = full(keys);
    setters.gemini(k.gemini);
    setters.zernio(k.zernio);
    setters.zernio_profile(k.zernio_profile);
    setGroqKey(k.groq);
    NAMES.filter((n) => !k[n]).forEach((n) => localStorage.removeItem(CACHE[n]));
    last.current = JSON.stringify(k);
  };

  useEffect(() => {
    if (!enabled) return;
    (async () => {
      const res = await apiJson('/api/me/keys');
      if (!res.enabled) return;
      let { keys } = res;
      if (!res.stored) {
        const owner = localStorage.getItem(OWNER);
        const local = !owner || owner === res.email ? nonEmpty(current) : {};
        keys = Object.keys(local).length ? (await save(local)).keys : {};
      }
      apply(keys);
      localStorage.setItem(OWNER, res.email);
      ready.current = true;
    })().catch(() => { /* keys stay in this browser */ });
  }, [enabled]);

  const snapshot = JSON.stringify(current);
  useEffect(() => {
    if (!ready.current || snapshot === last.current) return undefined;
    const id = setTimeout(() => {
      save(current).then(() => { last.current = snapshot; }).catch(() => {});
    }, 800);
    return () => clearTimeout(id);
  }, [snapshot]);
}
