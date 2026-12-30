// The team product-video library (/api/products), shared by its screens.
import { apiFetch, apiJson } from './api';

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

// Attach a product to a clip (null takes it off): {product, video_url}, the
// file to publish, rendered only when no fresh one exists.
export const setClipProduct = (jobId, clipIndex, choice) => apiJson('/api/clip/product', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ job_id: jobId, clip_index: clipIndex, product_id: choice?.id || null, layout: choice?.layout }),
});

// The /api/process fields for a choice (none when no product is picked).
export const productFields = (choice) => (choice
  ? { product_id: choice.id, product_layout: choice.layout } : {});
