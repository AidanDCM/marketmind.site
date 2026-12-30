# MarketMind Autopilot — Owner Manual

**Project:** MarketMind Autopilot  
**Repo:** `AidanDCM/marketmind.site`  
**Owner:** Aidan  
**Last updated:** 2026-06-24  
**Current status:** Hardening (Phase B — system hardening after slice roadmap complete)

---

## V2 research preview

Run `python -m marketmind.v2_research` from the repo root for a synthetic offline example. No credentials, API calls or live actions are used. Focused test: `python -m pytest -q tests/test_v2_research.py`. Existing V1 run/deploy instructions below remain unchanged. See [V2 North Star](docs/V2_NORTH_STAR.md).

For the isolated V2 SQLite evidence store and canonical offline CSV format, see [V2 evidence store](docs/V2_EVIDENCE.md). No V1 database migration is required.

For conservative identity resolution and labeled match quality, see [V2 matching](docs/V2_MATCHING.md). This is offline only and does not authenticate suppliers or source data.

For hypothetical cost/return/volume stress tests and cash timing, see [V2 scenarios](docs/V2_SCENARIOS.md). No real financial forecasts or transactions are generated.

For point-in-time offline research and scenario reconciliation, see [V2 replay](docs/V2_REPLAY.md). Use a frozen dataset; no live actions or demand forecasts.

For historical order-count coverage and missingness, see [V2 demand evidence](docs/V2_DEMAND.md). No future sales forecast.

For frozen evidence and integrated descriptive demand reports, see [V2 snapshots](docs/V2_SNAPSHOT.md). Retain original data and scenario inputs for reproducibility.

V2 competitive review now blocks dominated price/delivery offers and incomplete delivery evidence. Eligibility means simulation only, not commercial validation. See [review register](docs/V2_REVIEW.md).

## 1. What this project does

MarketMind Autopilot is a human-in-the-loop commerce operating system. It handles the
full loop from market research through kill/scale decisions — but never takes a high-risk
action without an explicit human approval.

```text
Research niche
  → Score product opportunity (scoring engine)
  → Estimate unit economics (break-even CAC, margins)
  → Generate offer spec (headline, bundle, FAQ, CTA)
  → Prepare Codex/developer handoff task
  → Human approval gate (Aidan approves or denies)
  → Build / launch
  → Record daily snapshots (visits, orders, ad spend, revenue)
  → Rule engine evaluates → CONTINUE / PAUSE / REVISE / KILL / SCALE
  → Log decision and lesson
  → Repeat
```

---

## 2. Normal operator use (Aidan's daily flow)

1. Open the desktop app (`npm run dev` in `desktop/`, backend running via `uvicorn`).
2. Check **Overview** — daily metrics, pending approvals, risks, recommendations.
3. Check **Approval Queue** — approve or deny any pending actions.
4. Check **Active Experiments** — review any experiments with kill/pause/scale rulings.
   - End experiments that have been killed.
   - Add notes to explain any decision you make.
5. Record a daily **Snapshot** for each active experiment (Snapshots page).
6. Review the **Trend** page for any experiment that has been running > 7 days.
7. Act on any approval that was approved: go to **Live Data** → execute (dry-run first).

---

## 3. Common operator tasks

| Task | Steps | Expected result | If it fails |
|---|---|---|---|
| Record a daily snapshot | Snapshots page → fill form → Submit | Row appears in the date table | Check the API is running; check the experiment ID matches exactly |
| Approve a pending action | Approval Queue → click Approve → add note | Status changes to Approved | Refresh the page; check the API is running |
| End a dead experiment | Active Experiments → expand card → End experiment | Status badge changes to ended | Check the API; check `ended_at` is set in DB |
| Add a note to an experiment | Active Experiments → expand card → Notes section → type + Add | Note appears below | API must be running |
| Check operator preflight | `GET /operator/preflight` or check Overview | `safe_to_operate: true` | See preflight response for blockers |
| Check local readiness (env + DB) | `python scripts/check_operator_readiness.py` | Exit 0; "Operator readiness passed" | Re-run with `--json`; use `--strict` to fail on warnings |
| Check deployed API readiness | `python scripts/check_operator_readiness.py --api` | Exit 0 against `MARKETMIND_API_BASE` | Set `MARKETMIND_API_TOKEN` if auth enabled; optional `--date` |
| Run tests | `python -m pytest -q` | All passing | Check ruff errors first; then read the failing test |
| Run local CI gate | `python scripts/local_ci.py` | Exit 0; appends `reports/local_ci/TEST_LOG.md` | Fix ruff/pytest failures first |
| Full deploy smoke (API running) | `python scripts/local_ci.py --full` | Deploy verify + operator readiness API checks | Start uvicorn; set `MARKETMIND_API_BASE` |
| Verify deployed API | `python scripts/verify_marketmind_deploy.py` | Exit 0; health, health-panel, readiness, integrations (no secret substrings) | API must be running at `MARKETMIND_API_BASE` |
| Deploy API (Docker) | `.\scripts\deploy_marketmind.ps1` from repo root | Health returns `ok`; preflight reachable | See `docs/DEPLOYMENT.md`; check `docker compose logs api` |
| Roll back API | `.\scripts\rollback_marketmind.ps1` then checkout prior SHA + redeploy | Previous version running | Volumes kept by default — DB survives stop |

---

## 4. Things Aidan must not do

- Never manually run an ad campaign outside the approval gate.
- Never manually edit the database to "fix" a snapshot — add a corrected snapshot instead.
- Never commit `.env` or any file with real API keys.
- Never execute a Stripe or Shopify write in dry_run=False mode without first confirming
  in the approval queue that the action was approved.
- Never delete a `logs/` file — rotate via the operator tools only.
- Never merge directly to `main` — all changes go through a PR.

---

## 5. Developer setup

### Local install

```bash
# Python backend
cd "C:/Users/Aidan/OneDrive/Desktop/E-Commerce Store/marketmind.site"
python -m venv .venv
.venv/Scripts/activate        # Windows
pip install -e ".[dev]"

# Frontend
cd desktop
npm install
```

### Environment variables (never paste real values here)

| Variable | Required? | Purpose | Example shape |
|---|---|---|---|
| `STRIPE_RESTRICTED_KEY` or `STRIPE_API_KEY` | For Stripe reads/writes | Stripe API auth (prefer restricted key) | `rk_test_...` or `sk_test_...` |
| `STRIPE_WEBHOOK_SECRET` | For webhook endpoint | Verify webhook signatures | `whsec_...` |
| `MARKETMIND_STRIPE_DRY_RUN` | Optional (default true) | Block live Stripe writes | `true` / `false` |
| `SHOPIFY_STORE_DOMAIN` | For Shopify reads/writes | Store domain | `mystore.myshopify.com` |
| `SHOPIFY_ACCESS_TOKEN` or `SHOPIFY_ADMIN_ACCESS_TOKEN` | For Shopify reads/writes | Admin API token | `shpat_...` |
| `MARKETMIND_SHOPIFY_READ_ONLY` | Optional (default true) | Block live Shopify writes | `true` / `false` |
| `SHOPIFY_WEBHOOK_SECRET` | For webhook endpoint | Verify webhook signatures | Any string |
| `MARKETMIND_GMAIL_ENABLED` | Optional | Enable Gmail draft integration | `true` / `false` |
| `GMAIL_CLIENT_ID` / `GMAIL_CLIENT_SECRET` / `GMAIL_REFRESH_TOKEN` | For live Gmail drafts | OAuth credentials | See Google Cloud console |
| `MARKETMIND_ENABLE_LIVE_WRITES` | Optional (default false) | Master switch for live commerce writes | `true` / `false` |
| `MARKETMIND_API_TOKEN` | Optional | Auth for the FastAPI backend | Any secure string |
| `MARKETMIND_CHECKLIST_MIN_VISITS` | Optional | Scale checklist: min visits | `100` |
| `MARKETMIND_CHECKLIST_MIN_ORDERS` | Optional | Scale checklist: min orders | `5` |
| `MARKETMIND_CHECKLIST_MIN_SPEND` | Optional | Scale checklist: min ad spend ($) | `50.0` |

Copy `.env.example` to `.env` and fill in real values locally. Never commit `.env`.
Canonical names are also enforced by `tests/test_docs_drift.py`.

### Run commands

```bash
# Start API (from repo root)
uvicorn marketmind.api.app:app --reload --port 8000

# Start desktop app (from desktop/)
npm run dev

# Run all tests
python -m pytest -q

# Lint
python -m ruff check .

# Alembic migration
alembic upgrade head

# Deploy API (Docker, Windows)
.\scripts\deploy_marketmind.ps1

# Roll back API (stop container; keeps volumes by default)
.\scripts\rollback_marketmind.ps1
```

### Rollback

```bash
git log --oneline -10          # find the last good commit
git checkout <sha> -- .        # restore files (do not push until confirmed working)
python -m pytest -q            # verify
.\scripts\deploy_marketmind.ps1   # redeploy
```

See `docs/issues/0002-deploy-rollback-runbook.md` for volume backup commands.

---

## 6. Health checks

| Check | How | Healthy | Unhealthy |
|---|---|---|---|
| API running | `GET /health` returns `{status: "ok"}` | `status: ok` | Server not running |
| Operator preflight | `GET /operator/preflight` | `safe_to_operate: true` | See `blockers` list |
| Tests | `python -m pytest -q` | All passing | Fix ruff, then failing tests |
| Pending approvals | Approval Queue page or `/approvals/pending` | Empty or all reviewed | Stale approvals blocking execution |

Logs: `logs/operator_events.jsonl` and `logs/mistakes.jsonl` — append-only operator records.

---

## 7. Decision log

| Date | Decision | Why | Alternatives considered | Owner |
|---|---|---|---|---|
| 2026-06-16 | Slice-based build: one PR per feature | Keeps CI clean; each slice is independently testable | Big-bang build | Aidan |
| 2026-06-16 | SQLite for local dev; alembic for migrations | Simple; swappable to Postgres later | Postgres from day 1 | Aidan |
| 2026-06-16 | Approval gate is DB-backed, not file-based | Survives restart; queryable | JSONL file | Aidan |
| 2026-06-23 | Mistake tracker + configurable checklist thresholds | Lessons persist across experiments; gates tunable per env | Hardcoded thresholds / notes-only lessons | Aidan |

---

## 8. Known risks and watch items

| Risk | Impact | Mitigation | Next action |
|---|---|---|---|
| Dry-run flag accidentally set to False | Real money spent without intent | All execution defaults to `dry_run=True`; approval required before any real run | Covered by `test_execute_defaults_to_dry_run` |
| Stripe/Shopify key leaked in log | Security incident | Logs must never print raw env vars; `.env` is gitignored | Audit log output before adding new logging |
| DB grows unbounded | Disk full on VPS | Snapshots are pruned-by-date queries; no explicit rotation yet | Add snapshot rotation script |
| Experiment ID collision | Wrong data merged | experiment_id is the primary key; POST /snapshots creates or updates | Document ID naming convention in AGENTS.md |

---

## 9. Parts-and-Pieces parts used

| Part | Source | How used in MarketMind | Local file |
|---|---|---|---|
| `event_ledger` | `parts/python/event_ledger` | Operator audit log at `logs/operator_events.jsonl` | `marketmind/event_ledger.py` |
| `approval_policy` | `parts/python/approval_policy` | Commerce-specific HIGH_RISK_ACTIONS list + gate logic | `marketmind/commerce_approval_policy.py` |
| `checklist_gate` | `parts/python/checklist_gate` | Experiment scale-readiness checklist | `marketmind/experiment_checklist.py` |
| `operator_status` | `parts/python/operator_status` | Operator preflight: pending approvals + experiments needing action | `marketmind/operator_preflight.py` |
| `mistake_tracker` | `parts/python/mistake_tracker` | Append-only experiment lessons at `logs/mistakes.jsonl` | `marketmind/mistake_tracker.py` |
| `commerce_operator_os` blueprint | `docs/blueprints/commerce_operator_os.md` | Entire system architecture | This repo |
| `AGENTS.md` template | `docs/templates/AGENTS.md` | AI/dev agent instructions | `AGENTS.md` |
| `OWNER_MANUAL` template | `docs/templates/OWNER_MANUAL_AND_ISSUE_LOG.md` | This file | `OWNER_MANUAL.md` |
| `OPERATING_INDEX` template | `docs/templates/OPERATING_INDEX.md` | Navigation front door | `OPERATING_INDEX.md` |

---

## 10. Final handoff checklist

- [x] Owner can explain what the project does.
- [x] Owner can run normal tasks using this manual.
- [x] Developer can install and run locally.
- [x] Developer can run tests.
- [x] Developer can deploy (see `docs/DEPLOYMENT.md` + `scripts/deploy_marketmind.ps1`).
- [x] Developer can roll back (see `scripts/rollback_marketmind.ps1` + `docs/issues/0002-deploy-rollback-runbook.md`).
- [x] Important logs are documented.
- [x] Known issues and fixes are dated in `docs/issues/`.
- [x] Regression tests exist for all important fixed issues (`test_execute_defaults_to_dry_run`).
- [ ] Reusable parts returned to Parts & Pieces (pending review).
