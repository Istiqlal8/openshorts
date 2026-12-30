// The team product-video library (/api/products), shared by its screens.
import { apiFetch } from './api';

export const PRODUCT_LAYOUTS = [
  { value: 'cover', label: 'over the clip' },
  { value: 'end', label: 'at the end' },
  { value: 'stack', label: 'below' },
  { value: 'top', label: 'above' },
];

export const DEFAULT_LAYOUT = 'cover';

export function errorText(e) {
  return e?.detail || e?.message || 'Something went wrong.';
}

export async function uploadProduct(file) {
  const form = new FormData();
  form.append('name', file.name.replace(/\.[^.]+$/, ''));
  form.append('file', file);
  const res = await apiFetch('/api/products', { method: 'POST', body: form });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || `Upload failed (${res.status})`);
  return body;
}

// The /api/process fields for a choice (none when no product is picked).
export const productFields = (choice) => (choice
  ? { product_id: choice.id, product_layout: choice.layout } : {});
