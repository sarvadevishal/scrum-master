import * as api from '../api.js';

const TYPES = ['update', 'blocker', 'risk', 'win', 'ask', 'decision'];

export async function mount(container) {
  let q = '';
  let selTypes = new Set();

  const load = async () => {
    const params = new URLSearchParams();
    if (q) params.set('q', q);
    selTypes.forEach(t => params.append('types', t));
    const items = await api.get('/api/history?' + params.toString());
    render(items);
  };

  const render = (items) => {
    container.innerHTML = `
      <div class="view-head">
        <div><h1>History</h1><div class="sub">All parsed items across every ingest. Searchable.</div></div>
      </div>
      <div class="card" style="margin-bottom:12px;">
        <input type="search" data-search placeholder="Search titles, bodies, owners..." value="${escapeHTML(q)}" id="q" />
        <div style="display:flex; gap:6px; margin-top:10px; flex-wrap:wrap;">
          ${TYPES.map(t => `<button class="btn small ${selTypes.has(t)?'primary':'ghost'}" data-type="${t}">${t}</button>`).join('')}
        </div>
      </div>
      <div class="card" style="padding:0;">
        ${items.length === 0 ? '<div class="empty" style="border:none;"><h3>No matches</h3></div>' :
          items.map(it => `
            <div class="item-row">
              <div class="type ${it.item_type}">${it.item_type}</div>
              <div style="flex:1;">
                <div>${escapeHTML(it.title)}</div>
                ${it.body ? `<div style="color:var(--text-muted); font-size:13px;">${escapeHTML(it.body).slice(0,200)}</div>` : ''}
                <div class="meta">
                  ${it.owner ? `<span class="pill">@${escapeHTML(it.owner)}</span>` : ''}
                  ${it.project ? `<span class="pill">${escapeHTML(it.project)}</span>` : ''}
                  ${it.status ? `<span class="pill">${escapeHTML(it.status)}</span>` : ''}
                </div>
              </div>
            </div>
          `).join('')}
      </div>
    `;

    const input = container.querySelector('#q');
    input.oninput = (e) => { q = e.target.value; clearTimeout(input._t); input._t = setTimeout(load, 250); };
    container.querySelectorAll('[data-type]').forEach(b => b.onclick = () => {
      const t = b.dataset.type;
      if (selTypes.has(t)) selTypes.delete(t); else selTypes.add(t);
      load();
    });
  };

  await load();
  return { unmount() {} };
}

function escapeHTML(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
