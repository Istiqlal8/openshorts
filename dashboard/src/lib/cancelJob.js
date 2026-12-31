import { apiJson } from './api';

// Stop a queued or running job. The server deletes its files.
export const cancelJob = (jobId) => apiJson(`/api/jobs/${jobId}/cancel`, { method: 'POST' });

export const confirmCancel = (count = 1) => window.confirm(count > 1
  ? `Cancel ${count} videos? Clips already made from them are deleted.`
  : 'Cancel this video? Clips already made from it are deleted.');
