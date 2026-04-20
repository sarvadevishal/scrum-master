import * as api from '../api.js';

export async function mount(container) {
  const s = await api.get('/api/settings');
  const costUSD = (s.usage_30d.cost_cents / 100).toFixed(2);

  container.innerHTML = `
    <div class="view-head">
      <div><h1>Settings</h1><div class="sub">API, models, usage, privacy.</div></div>
    </div>

    <div class="grid cols-2">
      <div class="card">
        <h3>AI Mode</h3>
        <p style="color:var(--text-muted); margin-bottom:12px;">
          ${s.api_key_set
            ? 'API key is configured. Full 5-agent pipeline active.'
            : 'No API key set. Running in fallback (regex + template) mode. To enable AI mode, add <code>ANTHROPIC_API_KEY=</code> to your <code>.env</code> file and restart.'}
        </p>
        <div style="display:flex; gap:8px; align-items:center;">
          <span class="pill ${s.api_key_set ? 'accent' : 'warn'}">${s.api_key_set ? 'AI mode' : 'Fallback mode'}</span>
          ${s.redact_sensitive ? '<span class="pill ok">Redact ON</span>' : '<span class="pill">Redact OFF</span>'}
        </div>
        <div style="margin-top:14px; font-size:13px; color:var(--text-muted);">
          Models in use: Haiku → <code>${s.models.haiku}</code>, Opus → <code>${s.models.opus}</code>
        </div>
      </div>

      <div class="card">
        <h3>Usage (last 30 days)</h3>
        <div class="grid cols-2">
          <div class="kpi">
            <div class="kpi-label">AI calls</div>
            <div class="kpi-value">${s.usage_30d.calls}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Est. cost</div>
            <div class="kpi-value">$${costUSD}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Tokens in</div>
            <div class="kpi-value">${formatNum(s.usage_30d.tokens_in)}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Tokens out</div>
            <div class="kpi-value">${formatNum(s.usage_30d.tokens_out)}</div>
          </div>
        </div>
      </div>

      <div class="card">
        <h3>Tier</h3>
        <p style="color:var(--text-muted);">Current: <strong>${s.tier}</strong></p>
        <p style="color:var(--text-muted); font-size:13px;">
          <strong>Solo</strong> ($19/mo) · <strong>Team</strong> ($49/mo) · <strong>Business</strong> ($149/mo)<br/>
          Team/Business tiers add: multi-user workspaces, Slack bot auto-ingest, webhooks, API, SSO (Business).
        </p>
      </div>

      <div class="card">
        <h3>Data & Privacy</h3>
        <p style="color:var(--text-muted); font-size:13px;">
          All data is stored locally in <code>./data/app.db</code>.
          Raw Slack paste only leaves your machine when AI mode is on — and only to Anthropic's API.
          Set <code>REDACT_SENSITIVE=true</code> in <code>.env</code> to strip emails/tokens before sending.
        </p>
      </div>
    </div>
  `;
  return { unmount() {} };
}

function formatNum(n) {
  if (n > 1_000_000) return (n/1_000_000).toFixed(1) + 'M';
  if (n > 1_000) return (n/1_000).toFixed(1) + 'k';
  return n.toString();
}
