import * as api from '../api.js';
import { toast } from '../toast.js';

const SAMPLE = `Standup — Wed 17 April

Ravi:
- Shipped Redshift → S3 parquet pipeline for finance mart [BDM]
- Blocked on IAM role for cross-account access — waiting on InfoSec since Mon

Priya:
- Airflow DAG refactor done, 30% runtime reduction [ETL]
- Risk: dbt upgrade to 1.8 may miss end-of-month deadline

Arjun:
- Launched realtime event ingestion, 2M events/hr peak [STREAM]
- Decided: going with Iceberg over Delta for new data lake

Meera:
- Need help: which team owns the customer dim for the Q2 CDP project?
- Ongoing: PII redaction module, ETA Friday`;

let _cleanup = null;

export async function mount(container) {
  container.innerHTML = `
    <div class="view-head">
      <div><h1>Ingest</h1><div class="sub">Paste your team's Slack status — get structured items + exec report in seconds.</div></div>
      <div style="display:flex; gap:8px;">
        <button class="btn ghost" id="btn-sample">Try sample</button>
        <button class="btn primary" id="btn-analyze">Analyze ⌘↵</button>
      </div>
    </div>

    <div class="grid" style="grid-template-columns: 1.1fr 1fr;">
      <div>
        <label>Raw Slack paste</label>
        <textarea id="paste" class="paste-area" placeholder="Paste your team's consolidated status here..."></textarea>
        <div style="display:flex; gap:8px; margin-top:8px; align-items:center;">
          <label style="margin:0;">Period:</label>
          <select id="period">
            <option value="daily">Daily</option>
            <option value="weekly" selected>Weekly</option>
            <option value="monthly">Monthly</option>
          </select>
          <span class="pill" id="char-count">0 chars</span>
        </div>
      </div>

      <div>
        <label>Pipeline</label>
        <div class="card">
          <div class="pipeline-steps" id="steps">
            <div class="step" data-s="parsing">Parse</div>
            <div class="step" data-s="analyzing">Analyze</div>
            <div class="step" data-s="linking">Link Goals</div>
            <div class="step" data-s="reporting">Report</div>
            <div class="step" data-s="insights">Insights</div>
          </div>
          <div id="result" style="margin-top:12px; color:var(--text-muted); font-size:13px;">
            Ready. Paste status and click Analyze.
          </div>
        </div>
      </div>
    </div>

    <div id="items-wrap" style="margin-top:24px;"></div>
  `;

  const paste = container.querySelector('#paste');
  paste.addEventListener('input', () => {
    container.querySelector('#char-count').textContent = paste.value.length + ' chars';
  });

  container.querySelector('#btn-sample').onclick = () => {
    paste.value = SAMPLE;
    paste.dispatchEvent(new Event('input'));
  };

  const analyze = async () => {
    const raw = paste.value.trim();
    if (!raw) { toast('Paste some status text first', 'warn'); return; }
    const period = container.querySelector('#period').value;
    const steps = container.querySelectorAll('.step');
    steps.forEach(s => s.classList.remove('active', 'done'));
    container.querySelector('#result').textContent = 'Analyzing...';
    // Visual progress pulse (we don't have SSE wired client-side yet)
    let i = 0;
    const pulse = setInterval(() => {
      if (i > 0) steps[i-1].classList.add('done');
      if (i < steps.length) { steps[i].classList.add('active'); i++; }
    }, 400);

    try {
      const res = await api.post('/api/ingest', { raw_text: raw, period_hint: period });
      clearInterval(pulse);
      steps.forEach(s => { s.classList.remove('active'); s.classList.add('done'); });

      container.querySelector('#result').innerHTML =
        `<strong>Done.</strong> Mode: <span class="pill ${res.mode === 'ai' ? 'accent' : 'warn'}">${res.mode}</span>
         · ${res.items_count} items · ${res.links_count} goal-linked · ${res.insights_count} insights · <a href="#/reports">View report</a>`;

      // Load the full ingest to show items
      const full = await api.get('/api/ingest/' + res.ingest_id);
      renderItems(container.querySelector('#items-wrap'), full);
      toast('Analyzed ' + res.items_count + ' items', 'ok');
    } catch (e) {
      clearInterval(pulse);
      steps.forEach(s => s.classList.remove('active'));
      container.querySelector('#result').textContent = 'Failed: ' + e.message;
      toast('Analyze failed: ' + e.message, 'err');
    }
  };

  container.querySelector('#btn-analyze').onclick = analyze;

  const keyHandler = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); analyze(); }
  };
  paste.addEventListener('keydown', keyHandler);

  _cleanup = () => paste.removeEventListener('keydown', keyHandler);
  return { unmount: () => { if (_cleanup) _cleanup(); _cleanup = null; } };
}

function renderItems(wrap, ingest) {
  if (!ingest.items?.length) { wrap.innerHTML = ''; return; }
  wrap.innerHTML = `
    <h3 style="margin-bottom:12px;">Parsed items (${ingest.items.length})</h3>
    <div class="card" style="padding:0;">
      ${ingest.items.map(it => `
        <div class="item-row" data-span-start="${it.raw_span_start ?? ''}" data-span-end="${it.raw_span_end ?? ''}">
          <div class="type ${it.item_type}">${it.item_type}</div>
          <div style="flex:1;">
            <div>${escapeHTML(it.title)}</div>
            ${it.body ? `<div style="color:var(--text-muted); font-size:13px; margin-top:4px;">${escapeHTML(it.body)}</div>` : ''}
            <div class="meta">
              ${it.owner ? `<span class="pill">@${escapeHTML(it.owner)}</span>` : ''}
              ${it.project ? `<span class="pill">${escapeHTML(it.project)}</span>` : ''}
              ${it.status ? `<span class="pill">${escapeHTML(it.status)}</span>` : ''}
              ${it.priority ? `<span class="pill">${escapeHTML(it.priority)}</span>` : ''}
              ${it.confidence < 0.7 ? `<span class="pill warn">conf ${it.confidence.toFixed(2)}</span>` : ''}
            </div>
          </div>
        </div>
      `).join('')}
    </div>
  `;
}

function escapeHTML(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
