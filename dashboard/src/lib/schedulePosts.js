import { apiJson } from './api';

const path = (id) => `/api/repliz/schedule/${id}`;

export const confirmDelete = (ids) => window.confirm(ids.length > 1 ? `Delete ${ids.length} posts?` : 'Delete this post?');

/** Returns what went wrong, or ''. */
export async function deletePosts(ids) {
  let failed = '';
  for (const id of ids) {
    try {
      await apiJson(path(id), { method: 'DELETE' });
    } catch (e) {
      failed = e?.detail || 'Could not delete. Try again.';
    }
  }
  return failed;
}

export const retryPost = (id) => apiJson(`${path(id)}/retry`, { method: 'POST' });

export const editPost = (id, change) => apiJson(path(id), {
  method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(change),
});
