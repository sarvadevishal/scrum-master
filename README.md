# Scrum Master — Executive Intelligence

Paste raw Slack status from your team → get exec-grade Daily/Weekly/Monthly reports, live 2026 OKR tracking, and a dashboard that surfaces risks before they become fires.

Built for engineering leaders who spend 4–5 hours/week synthesizing status updates.

---

## Quickstart

```bash
# 1. Create venv and install
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -e .

# 2. Copy env template (optional — app runs in fallback mode without an API key)
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux

# 3. Run
python run.py
```

Opens at **http://localhost:8787**. First run creates `./data/app.db` automatically.

---

## Modes

- **Fallback mode** (no `ANTHROPIC_API_KEY`): regex-based parser, keyword goal-linker, templated reports. Fully functional, deterministic.
- **AI mode** (API key set): 5-agent Claude pipeline (Parser → Analyzer → Goal-Linker → Reporter → Insight) with prompt caching. Richer analysis, auto-linking with rationale, executive insights.

Toggle visible at `GET /api/health`.

---

## Workflow

1. **Ingest** — Paste your team's consolidated Slack status into the Ingest tab. Hit `Cmd/Ctrl + Enter`.
2. **Dashboard** — KPIs, risks, blockers, and health update live. Toggle "since yesterday" for diff view.
3. **Reports** — Daily / Weekly / Monthly tabs auto-regenerate. Export to PDF, DOCX, Markdown, or copy as Slack.
4. **Goals (2026)** — Define OKR-style objectives and key results. Every ingest auto-links items to KRs with confidence scores; progress updates itself.
5. **History** — Full-text search every ingest. Trace any insight back to source.

---

## Keyboard

- `Cmd/Ctrl + K` — Command palette (fuzzy search everything)
- `g i` / `g d` / `g r` / `g g` / `g h` / `g s` — Jump to Ingest/Dashboard/Reports/Goals/History/Settings
- `n` — New ingest · `/` — Search · `?` — Shortcut help · `f` — Focus mode · `Esc` — Close

---

## ROI

- **Manual synthesis**: ~20 min per status round × 5–7 rounds/week = **~2 hours/week**
- **Monthly exec report drafting**: ~2 hours
- **Escalations missed**: priceless

App handles all three in seconds. Dashboard shows your running "time saved" counter.

---

## Architecture (brief)

```
Frontend (vanilla JS, no framework) ──► FastAPI ──► Services ──► SQLAlchemy ──► SQLite
                                                        │
                                                        └──► AI Pipeline (Anthropic) ──► 5 agents with prompt caching
```

- **Backend**: FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **DB**: SQLite local (WAL mode); Postgres-compatible schema for SaaS migration
- **Frontend**: Vanilla ES modules, hand-rolled design system (dark + glassmorphism)
- **Export**: reportlab (PDF), python-docx (DOCX), markdown, JSON

See [plan file](../../.claude/plans/lucky-roaming-stroustrup.md) for full architecture.

---

## Monetization Roadmap

Every query already filters by `tenant_id`. Every AI call already logs to `usage_events`. Every route already calls `get_current_user`. To ship multi-tenant SaaS:

1. Add JWT auth (swap `deps.get_current_user` stub → real decode)
2. Migrate SQLite → Postgres (`DB_URL` env change; Alembic re-runs)
3. Wire Stripe on `tenants.tier`
4. Enable tier limits in `core/limits.py`

Planned tiers:
- **Solo** ($19/mo) — 1 user, unlimited ingests, local or cloud
- **Team** ($49/mo) — up to 10 users, shared workspace, Slack bot auto-ingest
- **Business** ($149/mo) — up to 50 users, SSO, webhooks, API access, SLA

---

## Data Privacy

- All data stored locally in `./data/app.db` unless `DB_URL` points elsewhere
- Raw Slack paste never leaves the machine except for the Anthropic API call (AI mode only)
- `REDACT_SENSITIVE=true` in `.env` strips emails/tokens before sending to Claude
- Export/import full database as JSON from Settings — no lock-in

---

## Verify

```bash
# Smoke test
python run.py
# Then in another terminal:
curl http://localhost:8787/api/health
```

## Development

```bash
pip install -e ".[dev,export]"
pytest tests/
ruff check app/
```
