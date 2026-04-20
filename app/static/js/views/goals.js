import * as api from '../api.js';
import { toast } from '../toast.js';

const TEMPLATE = [
  {
    title: 'Cut ingest-pipeline cost per TB by 40%',
    description: 'Data platform efficiency — biggest infra line item.',
    category: 'technical', priority: 1,
    krs: [
      { title: 'Redshift RA3 cost/TB ≤ $8', metric_type: 'currency', start_value: 13, target_value: 8, current_value: 13, unit: '$/TB' },
      { title: 'Spot-instance coverage for EMR jobs', metric_type: 'percent', start_value: 20, target_value: 80, current_value: 20, unit: '%' },
    ],
  },
  {
    title: 'Ship real-time CDC lake with < 60s lag',
    description: 'Finance + Product need sub-minute data for Q3 launch.',
    category: 'technical', priority: 1,
    krs: [
      { title: 'p95 end-to-end lag (source → queryable)', metric_type: 'number', start_value: 900, target_value: 60, current_value: 900, unit: 'sec' },
      { title: 'Tables in CDC pipeline', metric_type: 'number', start_value: 3, target_value: 25, current_value: 3, unit: 'tables' },
    ],
  },
  {
    title: 'Level-up team on data-engineering best practice',
    description: 'Build bench strength; reduce lead dependency.',
    category: 'leadership', priority: 2,
    krs: [
      { title: 'Engineers running their own design reviews', metric_type: 'number', start_value: 1, target_value: 5, current_value: 1, unit: 'eng' },
      { title: 'Internal tech talks delivered', metric_type: 'number', start_value: 0, target_value: 8, current_value: 0, unit: 'talks' },
    ],
  },
];

export async function mount(container) {
  let goals = await api.get('/api/goals');
  let editing = null;

  const render = () => {
    container.innerHTML = `
      <div class="view-head">
        <div>
          <h1>Goals 2026</h1>
          <div class="sub">Objectives + Key Results. Progress auto-updates as your team's status links to KRs.</div>
        </div>
        <button class="btn primary" id="new-obj">+ New Objective</button>
      </div>

      ${goals.length === 0 ? `
        <div class="empty">
          <h3>No objectives yet</h3>
          <p>Start with a tailored template for a Big Data / Data Platform leader, or create from scratch.</p>
          <button class="btn primary" id="seed-tmpl" style="margin-top:12px;">Seed template (3 objectives)</button>
        </div>
      ` : goals.map(g => `
        <div class="goal" data-id="${g.id}">
          <div class="goal-title">
            <div>
              <strong style="font-size:17px;">${escapeHTML(g.title)}</strong>
              ${g.category ? `<span class="pill" style="margin-left:8px;">${escapeHTML(g.category)}</span>` : ''}
              <span class="pill ${statusClass(g.status)}" style="margin-left:4px;">${g.status}</span>
            </div>
            <div style="display:flex; gap:6px; align-items:center;">
              <span style="color:var(--text-muted); font-size:13px;">${Math.round(g.progress * 100)}%</span>
              <button class="btn small" data-edit="${g.id}">Edit</button>
              <button class="btn small danger" data-del="${g.id}">Delete</button>
            </div>
          </div>
          ${g.description ? `<div style="color:var(--text-muted); font-size:13px; margin-top:4px;">${escapeHTML(g.description)}</div>` : ''}
          <div class="bar" style="margin-top:10px;"><div class="bar-fill" style="width:${(g.progress * 100).toFixed(0)}%"></div></div>

          <div style="margin-top:12px;">
            ${g.key_results.map(kr => `
              <div class="kr">
                <div class="kr-head">
                  <div>${escapeHTML(kr.title)}</div>
                  <div style="color:var(--text-muted);">
                    ${kr.current_value}${kr.unit ? ' ' + escapeHTML(kr.unit) : ''} / ${kr.target_value}${kr.unit ? ' ' + escapeHTML(kr.unit) : ''}
                  </div>
                </div>
                <div class="bar"><div class="bar-fill" style="width:${(kr.progress * 100).toFixed(0)}%"></div></div>
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:4px;">
                  <span class="pill ${statusClass(kr.status)}">${kr.status}</span>
                  <button class="btn small" data-editkr="${kr.id}" data-obj="${g.id}">Update value</button>
                </div>
              </div>
            `).join('')}
            <div style="margin-top:10px;">
              <button class="btn ghost small" data-addkr="${g.id}">+ Add Key Result</button>
            </div>
          </div>
        </div>
      `).join('')}
    `;

    const refresh = async () => { goals = await api.get('/api/goals'); render(); };

    container.querySelector('#new-obj')?.addEventListener('click', async () => {
      const title = prompt('Objective title:');
      if (!title) return;
      const description = prompt('Short description (optional):') || '';
      await api.post('/api/goals', { title, description });
      toast('Objective created', 'ok'); refresh();
    });

    container.querySelector('#seed-tmpl')?.addEventListener('click', async () => {
      for (const t of TEMPLATE) {
        const obj = await api.post('/api/goals', {
          title: t.title, description: t.description, category: t.category, priority: t.priority,
        });
        for (const kr of t.krs) {
          await api.post(`/api/goals/${obj.id}/krs`, kr);
        }
      }
      toast('Seeded 3 objectives with KRs', 'ok'); refresh();
    });

    container.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', async () => {
      if (!confirm('Delete this objective and all its KRs?')) return;
      await api.del('/api/goals/' + b.dataset.del);
      toast('Objective deleted', 'warn'); refresh();
    }));

    container.querySelectorAll('[data-edit]').forEach(b => b.addEventListener('click', async () => {
      const g = goals.find(x => x.id == b.dataset.edit);
      const title = prompt('Objective title:', g.title);
      if (!title) return;
      const description = prompt('Description:', g.description || '') || '';
      await api.put('/api/goals/' + g.id, { title, description, category: g.category, priority: g.priority });
      refresh();
    }));

    container.querySelectorAll('[data-addkr]').forEach(b => b.addEventListener('click', async () => {
      const title = prompt('KR title:');
      if (!title) return;
      const target = parseFloat(prompt('Target value:', '100') || '100');
      const unit = prompt('Unit (e.g. %, $, sec):', '%') || '';
      const metric_type = unit === '$' ? 'currency' : unit === '%' ? 'percent' : 'number';
      await api.post(`/api/goals/${b.dataset.addkr}/krs`, {
        title, metric_type, start_value: 0, target_value: target, current_value: 0, unit,
      });
      refresh();
    }));

    container.querySelectorAll('[data-editkr]').forEach(b => b.addEventListener('click', async () => {
      const g = goals.find(x => x.id == b.dataset.obj);
      const kr = g.key_results.find(k => k.id == b.dataset.editkr);
      const curV = prompt(`Current value (${kr.unit || ''}):`, kr.current_value);
      if (curV === null) return;
      await api.put('/api/krs/' + kr.id, {
        title: kr.title, metric_type: kr.metric_type,
        start_value: kr.start_value, target_value: kr.target_value,
        current_value: parseFloat(curV), unit: kr.unit,
      });
      refresh();
    }));
  };

  render();
  return { unmount() {} };
}

function statusClass(s) {
  return s === 'on_track' || s === 'done' ? 'ok'
       : s === 'at_risk' ? 'warn'
       : s === 'off_track' ? 'danger' : '';
}
function escapeHTML(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
