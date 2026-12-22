// A member's own Groq key (transcription). Blank = the server's key.
// With the team login on, useMemberKeys keeps it in the member's account.
const STORAGE = 'groq_key_v1';
export const GROQ_EVENT = 'os:groq-key';

export const getGroqKey = () => {
  try { return localStorage.getItem(STORAGE) || ''; } catch { return ''; }
};

export const setGroqKey = (key) => {
  try {
    if (key) localStorage.setItem(STORAGE, key);
    else localStorage.removeItem(STORAGE);
  } catch { /* private mode */ }
  window.dispatchEvent(new Event(GROQ_EVENT));
};

export const groqHeader = () => {
  const key = getGroqKey();
  return key ? { 'X-Groq-Key': key } : {};
};
