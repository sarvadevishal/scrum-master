import * as api from '../api.js';
import { toast } from '../toast.js';
import { renderMarkdown } from '../widgets/markdown.js';

export async function mount(container) {
  const [daily, weekly, monthly] = await Promise.all([
    api.get('/api/reports?period=daily&limit=10'),
    api.get('/api/reports?period=weekly&limit=10'),
    api.get('/api/reports?period=monthly&limit=10'),
  ]);
  const all = { daily, weekly, monthly };
  let active = daily.length ? 'daily' : weekly.length ? 'weekly' : monthly.length ? 'monthly' : 'daily';

  const render = () => {
    const reps = all[active];
    const cur = reps[0];
    container.innerHTML = `
      <div class="view-head">
        <div>
          <h1>Reports</h1>
          <div class="sub">Auto-generated from your ingests. Exportable.</div>
        </div>
        <div style="display:flex; gap:6px;">
          <button class="btn ${active==='daily'?'primary':'ghost'}" data-p="daily">Daily (${daily.length})</button>
          <button class="btn ${active==='weekly'?'primary':'ghost'}" data-p="weekly">Weekly (${weekly.length})</button>
          <button class="btn ${active==='monthly'?'primary':'ghost'}" data-p="monthly">Monthly (${monthly.length})</button>
        </div>
      </div>

      ${cur ? `
        <div class="card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
            <div>
              <div style="color:var(--text-muted); font-size:12px; text-transform:uppercase; letter-spacing:.08em;">
                ${cur.period_start} → ${cur.period_end} · Mode: ${cur.generation_mode}
              </div>
            </div>
            <div style="display:flex; gap:6px;">
              <button class="btn small" data-export="md">Markdown</button>
              <button class="btn small" data-export="slack">Copy as Slack</button>
              <button class="btn small" data-export="pdf">PDF</button>
              <button class="btn small" data-export="docx">DOCX</button>
              <button class="btn small" data-export="json">JSON</button>
            </div>
          </div>
          <div class="md">${renderMarkdown(cur.body_md)}</div>
        </div>

        ${reps.length > 1 ? `
          <h3 style="margin:24px 0 12px;">Previous ${active} reports</h3>
          <div class="card" style="padding:0;">
            ${reps.slice(1).map(r => `
              <div class="item-row">
                <div style="flex:1;">
                  <strong>${escapeHTML(r.title)}</strong>
                  <div style="color:var(--text-muted); font-size:12px;">${new Date(r.generated_at).toLocaleString()}</div>
                </div>
                <button class="btn small" data-view="${r.id}">Open</button>
              </div>
            `).join('')}
          </div>` : ''}
      ` : `
        <div class="empty"><h3>No ${active} reports yet</h3>Run an ingest with period = ${active}.</div>
      `}
    `;

    container.querySelectorAll('[data-p]').forEach(b => b.onclick = () => { active = b.dataset.p; render(); });
    container.querySelectorAll('[data-export]').forEach(b => b.onclick = async () => {
      if (!cur) return;
      const fmt = b.dataset.export;
      try {
        if (fmt === 'slack') {
          const res = await fetch('/api/export/' + cur.id + '?fmt=slack');
          const text = await res.text();
          await navigator.clipboard.writeText(text);
          toast('Copied Slack-formatted report', 'ok');
          return;
        }
        window.open('/api/export/' + cur.id + '?fmt=' + fmt, '_blank');
      } catch (e) { toast(e.message, 'err'); }
    });
    container.querySelectorAll('[data-view]').forEach(b => b.onclick = async () => {
      const id = b.dataset.view;
      const r = await api.get('/api/reports/' + id);
      all[active] = [r].concat(all[active].filter(x => x.id !== r.id));
      render();
    });
  };

  render();
  return { unmount() {} };
}

function escapeHTML(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
