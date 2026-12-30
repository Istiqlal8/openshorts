import { apiFetch, apiJson } from './api';
import { setClipProduct } from './productLibrary';

// Combine the clips still waiting for their product one request at a time: all
// of them inside the ZIP request would outlast the proxy's timeout.
async function combinePending(jobId) {
  const { result } = await apiJson(`/api/status/${jobId}`);
  const clips = result?.clips || [];
  for (let i = 0; i < clips.length; i++) {
    if (clips[i].product && !clips[i].product_url) await setClipProduct(jobId, i, clips[i].product);
  }
}

// Save every clip of a job as one ZIP.
export async function downloadZip(jobId) {
  await combinePending(jobId);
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
