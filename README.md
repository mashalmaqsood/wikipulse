# WikiPulse

A live dashboard that watches Wikipedia's recent-changes stream in real time, surfaces what's trending, and uses an LLM to summarize activity and flag edits that look like vandalism.

Built as a take-home technical assessment. See [AI_LOG.md](AI_LOG.md) for how AI tools were used while building this.

## Features

- Live ingestion from Wikimedia's public recent-changes SSE stream, with an offline replay mode for development and demos
- A true edits-per-minute count (edits in the last 60 seconds) and the top 10 most-edited pages in the last 5 minutes, both computed globally and broken down per wiki
- A live feed of recent edits, filterable by wiki
- An AI-generated "pulse summary" of current trends, refreshed periodically
- AI-assisted vandalism flagging: a free rule-based filter decides which edits are worth an LLM call; the LLM returns a verdict (`vandalism` / `clean` / `uncertain`) and a short reason
- Dashboard: stat tiles with a trend sparkline, a ranked pages list, a pausable/filterable live feed, and automatic + manual light/dark theming

## Tech stack

| | |
|---|---|
| Backend | Python, FastAPI, httpx, Pydantic, pytest |
| Frontend | React, TypeScript, Vite |
| AI | Groq (OpenAI-compatible chat completions API) |
| Real-time transport | Server-Sent Events (SSE), both for ingestion (Wikimedia → backend) and delivery (backend → browser) |
| Containerization | Docker / docker-compose (optional — see [Running with Docker](#running-with-docker)) |
| E2E testing | Playwright (see [End-to-end test](#end-to-end-test-playwright)) |

No database — all state is an in-memory rolling window, discarded once it ages out (see [Key decisions](#key-decisions--assumptions)).

## Project structure

```
wikipulse/
├── backend/
│   ├── app/
│   │   ├── main.py                   FastAPI app, lifespan, GET /stream (SSE)
│   │   ├── config.py                 Settings, loaded from .env
│   │   ├── models/events.py          RecentChangeEvent (validated event schema)
│   │   └── services/
│   │       ├── live_stream.py        Live Wikimedia SSE client (reconnect/backoff)
│   │       ├── replay_stream.py      Paced offline replay of sample_events.jsonl
│   │       ├── pipeline.py           Shared parse/validate step for both sources
│   │       ├── stats_engine.py       5-minute rolling stats (edits/min, top pages)
│   │       ├── feed_buffer.py        Last 50 edits for the live feed
│   │       ├── ingest_runner.py      Wires ingestion into stats + feed
│   │       ├── ai_client.py          Thin HTTP client for the LLM provider
│   │       ├── pulse_summary.py      Cached AI trend summary
│   │       ├── vandalism_filter.py   Free, rule-based pre-filter
│   │       ├── vandalism_checker.py  Rule filter + LLM verdict
│   │       └── rate_limiter.py       Shared per-minute LLM call budget
│   ├── tests/                        29 pytest tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.tsx                   Dashboard layout and state
│       ├── components/               StatTile, LiveFeed, TopPagesList, etc.
│       ├── hooks/                    useWikiPulseStream (SSE client), useTheme
│       ├── types/wikipulse.ts        Types matching the backend's JSON payload
│       └── lib/
├── e2e/                               Separate package (Playwright is a dev/test
│   │                                  tool, never part of the shipped app)
│   ├── playwright.config.ts           Starts the frontend dev server, points at it
│   └── tests/dashboard.spec.ts        4 checks: live data, wiki filter, theme, pause
└── sample_events.jsonl               Recorded stream, used by replay mode
```

## Getting started

### Prerequisites

- Python 3.10+ (for `X | None` union syntax used throughout; developed on 3.14)
- Node.js 20.19+ or 22.12+ (required by this project's Vite version), and npm

### Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment (pick the line for your shell):

```bash
source venv/Scripts/activate        # Windows, Git Bash
.\venv\Scripts\Activate.ps1         # Windows, PowerShell
source venv/bin/activate            # macOS / Linux
```

```bash
pip install -r requirements.txt
cp .env.example .env
```

**Easiest first run — no API key, no internet required.** The defaults in `.env.example` already set `STREAM_SOURCE=live` and leave `LLM_API_KEY` blank; for a zero-setup first look, instead set:
- `STREAM_SOURCE=replay` — replays `sample_events.jsonl` instead of connecting to the real Wikimedia stream
- `LLM_API_KEY` left blank — the AI features (pulse summary, vandalism verdicts) degrade gracefully and simply stay empty rather than failing

This gets the full dashboard working end to end with no external dependencies at all. Once that works, switch to the real thing:
- `STREAM_SOURCE=live` to connect to the actual Wikimedia stream
- `LLM_API_KEY` set to a Groq API key (free tier, no card required; see [console.groq.com](https://console.groq.com)) to see real pulse summaries and vandalism verdicts — note this needs internet access for the LLM calls even while `STREAM_SOURCE=replay`, since replay only replaces the Wikipedia connection, not the AI provider

Run it:

```bash
uvicorn app.main:app --reload --port 8001
```

Port 8001 (not the default 8000) because 8000 fell inside a reserved port range on the development machine (a known Windows networking quirk, not a backend requirement) — any free port works, as long as the frontend's `VITE_API_BASE_URL` matches it.

Check it's up: `http://127.0.0.1:8001/health` should return `{"status":"ok"}`.

**All backend environment variables** (`backend/.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `WIKIPEDIA_STREAM_URL` | Wikimedia's public recentchange endpoint | Where the live source connects |
| `FRONTEND_ORIGIN` | `http://localhost:5173` | CORS allow-origin for the frontend dev server |
| `LLM_API_KEY` | *(empty)* | Groq API key; AI features no-op gracefully if unset |
| `LLM_MODEL` | `openai/gpt-oss-20b` | Model name sent to the chat-completions endpoint |
| `LLM_API_URL` | Groq's endpoint | Any OpenAI-compatible chat-completions URL |
| `LLM_RATE_LIMIT_PER_MINUTE` | `30` | Shared budget (pulse summary + vandalism checks together), enforced by `rate_limiter.py`, called from `ai_client.py`, matching the configured model's published limit |
| `STREAM_SOURCE` | `live` | `live` or `replay` |
| `REPLAY_SPEED` | `1.0` | Replay playback speed multiplier (only used in replay mode) |
| `REPLAY_LOOP` | `true` | Whether replay restarts after reaching the end of the file |

### Frontend

In a **second terminal**, from the repo root (leave the backend running in the first one):

```bash
cd frontend
npm install
cp .env.example .env    # defaults already point at http://127.0.0.1:8001
npm run dev
```

Open `http://localhost:5173`.

### Running tests

```bash
cd backend
source venv/Scripts/activate    # or the equivalent for your shell, as above
python -m pytest tests/ -v
```

29 tests covering parsing/malformed data, the rolling stats window, the feed buffer, the end-to-end ingestion path, the `/stream` endpoint, and the AI code path's failure handling — both "no API key configured" and "the provider returned an error/malformed response" are exercised. All AI-related tests run with an empty API key or a mocked response, so the suite never makes a real network call.

Frontend has no component tests yet; it is typechecked and linted on every change:

```bash
cd frontend
npx tsc -p tsconfig.app.json --noEmit
npx oxlint
npm run build
```

### End-to-end test (Playwright)

Not Selenium/C# as the brief suggested — the whole stack is already Python/TypeScript, so a new .NET toolchain for one smoke test would add onboarding overhead without adding value. Playwright is already part of the Node ecosystem this project uses, auto-waits for elements (fewer flaky tests), and drives Chromium/Firefox/WebKit through one API.

**Requires the backend already running** (in `replay` mode, for deterministic data — see [Backend setup](#backend)); the Playwright config only starts the frontend dev server itself, since orchestrating the Python backend's venv from a Node config isn't portable across Windows/macOS/Linux.

```bash
cd e2e
npm install
npx playwright install chromium --with-deps   # first time only
npm test
```

One spec file (`e2e/tests/dashboard.spec.ts`), four focused checks rather than one long test for clearer failures: the dashboard actually connects and shows live data end to end, the wiki filter narrows the feed correctly, the theme toggle switches `<html data-theme>`, and pausing the feed shows/hides the paused banner. All 4 pass against a running backend + a real Chromium browser.

## Architecture

```
Wikimedia SSE stream ──┐
                        ├──► pipeline.py (parse + validate) ──► StatsEngine
sample_events.jsonl ────┘                                   └──► FeedBuffer
                                                                      │
                                                     background task  │
                                              ┌───────────────────────┘
                                              ▼
                                   vandalism_checker (rule filter, then
                                   LLM only for flagged edits — runs as
                                   a background task, never blocks ingestion)
                                              │
GET /stream (SSE, every 1.5s) ◄── stats snapshot + feed + pulse_summary
        │
        ▼
React dashboard (EventSource)
```

Two interchangeable raw sources (live stream, offline replay) feed one shared parsing pipeline, so the dashboard behaves identically regardless of where the data came from — this was the first and most load-bearing design decision, made before anything else was built.

## Key decisions & assumptions

| Decision | Why |
|---|---|
| In-memory state, no database | Only "the last 5 minutes" is ever needed; nothing is queried historically. A DB would add write latency and operational overhead for data meant to be discarded. |
| Window measured by local arrival time, not each event's own timestamp | The replay source (`sample_events.jsonl`) has fixed, recorded dates. Using an event's own timestamp would make the rolling window permanently empty in replay mode. |
| SSE over WebSocket, both directions | Data only ever flows server → client; the dashboard doesn't need to send anything back (wiki filtering is client-side on data already received). SSE is simpler, reconnects automatically on the browser side, and needs no extra dependency. |
| Qualifying events = `edit` and `new` only | `log` (admin actions) and `categorize` (tag changes) aren't content edits; counting them would misrepresent "trending" activity. |
| Wiki filter is client-side | The backend precomputes both a global view and a per-wiki breakdown on every tick; the client just picks which slice to show. This avoids re-implementing the same aggregation logic twice (once server-side, once in the browser) and avoids per-connection server state. At a much larger concurrent-viewer scale, server-side filtered subscriptions would be the better trade — noted below. |
| Vandalism detection is two-stage (free rule filter, then LLM) | Calling an LLM on every single edit is neither affordable nor fast enough at Wikipedia's edit volume. A cheap, synchronous rule filter (large deletion, IP-style username, large change with no edit summary) decides which edits are even worth asking the LLM about. |
| Vandalism checks run as a background task | An LLM call can take 1–2 seconds; running it inline in the ingestion loop would block processing of every subsequent edit. Each flagged edit's check is fired off independently and attaches its result to the feed item once it resolves. |
| LLM provider: Groq, `openai/gpt-oss-20b` | Groq was chosen because its free tier (30 req/min, 1,000 req/day on this model, published up front) needs no payment method, and the model supports structured JSON output, which the vandalism checker relies on for its verdict + reason. OpenAI/Anthropic were ruled out only because neither offers a comparable no-card free tier; a local model (Ollama) was ruled out over reliability risk during a live demo. |
| A shared, enforced per-minute LLM budget (`rate_limiter.py`), not just a documented limit | In `replay` mode the rate is naturally low, but Wikipedia's real live stream can flag more edits per minute than the free tier allows (many `edit`/`new` events, plus IP-style usernames or large deletions among them) — without a real guard, a live-mode demo would start hitting 429s and silently degrade. Every LLM call (pulse summary and vandalism checks alike) now draws from one shared, config-driven budget; once it's spent for the minute, a flagged edit is labeled `"rule_only"` (flagged, not AI-reviewed) instead of being silently dropped or retried into further rate-limit errors. |
| Pulse summary is lazily cached (60s), behind an `asyncio.Lock` | Regenerating it on every 1.5s broadcast tick, for every connection, would burn through the daily request quota inside a few hours of normal development. It's regenerated only when stale *and* actually requested, mirroring the same "only do the work when it's asked for" approach as the stats window's own eviction. The lock exists for a narrower reason: with several browser tabs open, more than one could notice the cache went stale in the same instant and each fire its own LLM call. The lock makes only the first one actually call the LLM; the rest wait, then read the now-fresh cache instead of duplicating the request. |
| Both services deployed on one platform (Render), not split across providers | A split deployment (static frontend on a CDN platform like Vercel/Netlify, backend on a server host) is the more common production pattern — it's genuinely better at a large, globally-distributed scale. For a single-demo assessment, one platform means one dashboard, one set of logs, and no CORS/coordination overhead between two providers, for no real downside at this scale. |
| Feed items carry Wikipedia's own `id`, used as the React key (`wiki`+`id` combined) | Originally keyed by array index. Since the feed is newest-first and constantly reordered, index-based keys risk React reusing the wrong DOM node for a different edit between renders. Wikipedia's raw `id` is only unique *within one wiki's own database*, not globally, so the key combines `wiki` and `id` rather than trusting `id` alone. |
| `requirements.txt` lists only directly-imported packages (7, not the original 29) | The original file was a raw `pip freeze` dump, pinning transitive dependencies (`colorama`, `watchfiles`, etc.) as if they were direct ones. Trimmed to what the code actually imports, then verified by installing into a brand-new virtualenv and re-running the full test suite against it — not just assumed safe to cut. |

## Running with Docker

```bash
docker compose up -d
```

This builds and starts both containers: backend on `http://localhost:8001`, frontend on `http://localhost:5173`. Requires `backend/.env` to already exist (see [Backend setup](#backend) above) — `docker compose` reads it via `env_file`, the same file used for a non-Docker run. The backend image runs as a non-root user; the frontend is a multi-stage build (Node to build the static assets, then served by a plain `nginx:alpine`, no Node runtime in the final image).

```bash
docker compose down
```

stops and removes both containers.

Verified end to end: both containers start, `/health` returns `{"status":"ok"}`, and `/stream` emits real data from inside the container.

## Live demo

- **Frontend:** https://wikipulse-1-ftsv.onrender.com
- **Backend:** https://wikipulse-6whc.onrender.com

Both run on Render's free tier, in replay mode by default (so a public link can't exhaust the LLM free-tier quota). The free tier spins down after inactivity — the first request after a quiet period can take 30-50 seconds to wake the backend back up.

## What I'd do with more time

- **Server-side filtered subscriptions.** At a larger number of concurrent viewers, broadcasting the full unfiltered feed to everyone and filtering client-side stops being free; a per-connection subscription model (naturally suited to WebSocket) would scale better.
- **Horizontal scaling for stats and the feed buffer.** Both currently live in a single process; running multiple backend instances would need a shared store (e.g. Redis) behind them so every instance serves a consistent view.
- **A Go ingestion service — considered, deliberately not built.** At this project's scale (one Wikimedia stream), Python's `asyncio` already handles the concurrency cleanly; a second language would add operational surface area without a clear performance win here.

## Assumptions made without an explicit requirement

- The 5-minute window is only specified by the brief for the top-pages feature. An earlier version of this project reused that same window for "edits per minute" too (as a 5-minute average), for a single shared data structure. On review, that didn't match the brief's literal wording closely enough to defend as "edits per minute" — it's now a true last-60-seconds count instead, computed from the same underlying window by filtering to a shorter cutoff, so no second data structure was actually needed.
- "Filter by wiki" was applied to the whole dashboard (stats and feed), not only the live feed, since computing the per-wiki breakdown everywhere cost almost nothing extra.
