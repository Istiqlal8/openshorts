import { apiFetch } from './api';

// Save every clip of a job as one ZIP.
export async function downloadZip(jobId) {
  const res = await apiFetch(`/api/jobs/${jobId}/download-all`);
  if (!res.ok) throw new Error(await res.text());
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement('a');
  a.href = url;
  a.download = `openshorts_clips_${jobId.slice(0, 8)}.zip`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
