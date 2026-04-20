// Fetch wrapper with auth header seam + error normalization.
const BASE = '';

export async function api(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  // Auth seam — when tokens land, read from localStorage.
  const tok = localStorage.getItem('sm_token');
  if (tok) headers['Authorization'] = 'Bearer ' + tok;
  const res = await fetch(BASE + path, { ...opts, headers });
  if (!res.ok) {
    let msg = res.statusText;
    try { const j = await res.json(); msg = j.error?.message || msg; } catch { /* empty */ }
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('application/json')) return res.json();
  return res;
}

export const get = (p) => api(p);
export const post = (p, body) => api(p, { method: 'POST', body: JSON.stringify(body) });
export const put = (p, body) => api(p, { method: 'PUT', body: JSON.stringify(body) });
export const del = (p) => api(p, { method: 'DELETE' });
