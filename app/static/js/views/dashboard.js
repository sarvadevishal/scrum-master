import * as api from '../api.js';

const KPI_LABELS = {
  items_parsed: 'Items parsed',
  blockers_open: 'Blockers',
  risks_open: 'Risks',
  wins: 'Wins',
  team_health: 'Team Health',
  sentiment: 'Sentiment',
};

export async function mount(container) {
  const data = await api.get('/api/dashboard');

  const kpiTile = (k) => {
    const label = KPI_LABELS[k.key] || k.key;
    const delta = k.delta;
    const dir = delta > 0.001 ? 'up' : (delta < -0.001 ? 'down' : '');
    return `
      <div class="kpi">
        <div class="kpi-label">${label}</div>
        <div class="kpi-value">${formatKPI(k.key, k.value)}</div>
        <div class="kpi-delta ${dir}">${dir ? (delta > 0 ? '▲' : '▼') + ' ' + Math.abs(delta).toFixed(2) : '—'} since 24h</div>
      </div>`;
  };

  const timeSaved = data.time_saved_minutes || 0;
  const hrs = Math.floor(timeSaved / 60), mins = timeSaved % 60;
  const timeLabel = timeSaved >= 60 ? `${hrs}h ${mins}m` : `${mins}m`;

  container.innerHTML = `
    <div class="view-head">
      <div>
        <h1>Dashboard</h1>
        <div class="sub">${data.last_ingest_at ? 'Last ingest ' + new Date(data.last_ingest_at).toLocaleString() : 'No ingests yet'}</div>
      </div>
      <div class="pill accent">⏱ Saved you ~${timeLabel} to date</div>
    </div>

    ${data.last_summary ? `
      <div class="card" style="margin-bottom:16px;">
        <div style="font-size:12px; color:var(--text-muted); text-transform:uppercase; letter-spacing:.08em;">Executive summary</div>
        <div style="font-size:17px; margin-top:6px;">${escapeHTML(data.last_summary)}</div>
      </div>` : ''}

    <div class="grid cols-3" style="margin-bottom:16px;">
      ${(data.kpis || []).map(kpiTile).join('') || '<div class="empty"><h3>No data yet</h3>Create your first ingest.</div>'}
    </div>

    <div class="grid cols-2">
      <div class="card">
        <h3>Open blockers</h3>
        ${(data.blockers || []).length
          ? data.blockers.map(b => `<div style="padding:8px 0; border-bottom:1px solid var(--border);">
                <div>${escapeHTML(b.title)}</div>
                ${b.owner ? `<span class="pill">@${escapeHTML(b.owner)}</span>` : ''}
              </div>`).join('')
          : '<div style="color:var(--text-muted);">No blockers. 🎉</div>'}
      </div>
      <div class="card">
        <h3>Risks</h3>
        ${(data.risks || []).length
          ? data.risks.map(r => `<div style="padding:8px 0; border-bottom:1px solid var(--border);">
                <div>${escapeHTML(r.title)}</div>
                ${r.owner ? `<span class="pill warn">@${escapeHTML(r.owner)}</span>` : ''}
              </div>`).join('')
          : '<div style="color:var(--text-muted);">No risks flagged.</div>'}
      </div>
    </div>

    <div style="margin-top:16px;">
      <h3 style="margin-bottom:12px;">2026 Goal health</h3>
      ${(data.goal_progress || []).length
        ? data.goal_progress.map(g => `
            <div class="card" style="margin-bottom:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <strong>${escapeHTML(g.title)}</strong>
                <span class="pill ${statusClass(g.status)}">${g.status}</span>
              </div>
              <div class="bar" style="margin-top:8px;">
                <div class="bar-fill" style="width:${(g.progress * 100).toFixed(0)}%;"></div>
              </div>
              <div style="font-size:12px; color:var(--text-muted); margin-top:4px;">
                ${(g.progress * 100).toFixed(0)}% · ${g.krs.length} KRs
              </div>
            </div>`).join('')
        : '<div class="empty"><h3>No goals yet</h3><a href="#/goals">Create your 2026 goals →</a></div>'}
    </div>
  `;

  return { unmount() {} };
}

function formatKPI(key, v) {
  if (key === 'team_health') return Math.round(v) + '/100';
  if (key === 'sentiment') return (v >= 0 ? '+' : '') + v.toFixed(2);
  return Math.round(v);
}
function statusClass(s) {
  return s === 'on_track' || s === 'done' ? 'ok'
       : s === 'at_risk' ? 'warn'
       : s === 'off_track' ? 'danger' : '';
}
function escapeHTML(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
