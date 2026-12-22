// A member's own Groq key (transcription), kept in this browser only.
// Blank = the server's key.
const STORAGE = 'groq_key_v1';

export const getGroqKey = () => {
  try { return localStorage.getItem(STORAGE) || ''; } catch { return ''; }
};

export const setGroqKey = (key) => {
  try {
    if (key) localStorage.setItem(STORAGE, key);
    else localStorage.removeItem(STORAGE);
  } catch { /* private mode */ }
};

export const groqHeader = () => {
  const key = getGroqKey();
  return key ? { 'X-Groq-Key': key } : {};
};
