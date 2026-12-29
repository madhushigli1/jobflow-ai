<h1 align="center">JobFlow AI</h1>

<p align="center">
  <strong>Land your next role, on autopilot.</strong>
</p>

<p align="center">
  An intelligent job platform — AI-matched roles, a drag-and-drop application tracker,<br/>
  and AI tools that write your cover letters — in an editorial-luxe, neo-brutalist UI.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js-16-black?style=flat" alt="Next.js 16">
  <img src="https://img.shields.io/badge/React-19-149ECA?style=flat" alt="React 19">
  <img src="https://img.shields.io/badge/TypeScript-5-blue?style=flat" alt="TypeScript 5">
  <img src="https://img.shields.io/badge/Tailwind%20CSS-v4-06B6D4?style=flat" alt="Tailwind CSS v4">
  <img src="https://img.shields.io/badge/FastAPI-Python%203.13-009688?style=flat" alt="FastAPI on Python 3.13">
  <img src="https://img.shields.io/badge/PostgreSQL-Redis-336791?style=flat" alt="PostgreSQL and Redis">
  <img src="https://img.shields.io/badge/AI-Claude-D97757?style=flat" alt="Claude">
  <img src="https://img.shields.io/badge/design-editorial%20%2F%20neo--brutalist-E63329?style=flat" alt="Editorial / neo-brutalist design">
</p>

<p align="center">
  <a href="#product-tour">Product Tour</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#design-system">Design System</a> •
  <a href="#folder-structure">Folder Structure</a> •
  <a href="#run-locally">Run locally</a> •
  <a href="#backend">Backend</a> •
  <a href="#testing-and-ci">Testing</a> •
  <a href="#tech-stack">Tech Stack</a> •
  <a href="docs/README.md">Full Docs</a>
</p>

<p align="center">
  <a href="https://github.com/madhushigli1/jobflow-ai/blob/main/docs/assets/jobflow-ai-film.mp4">
    <img src="docs/assets/jobflow-ai-film.webp" width="800" alt="JobFlow AI in motion: a search, a role on the board moving from Applied to Offer, and two tabs that stay in step" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/madhushigli1/jobflow-ai/blob/main/docs/assets/jobflow-ai-film.mp4"><strong>Watch the film with sound</strong></a> (52 seconds) •
  <a href="https://madhushigli.cloud/work/jobflow-ai"><strong>Try it in your browser</strong></a> (sample data)
</p>

---

JobFlow AI matches job seekers to roles by AI fit score, tracks every application on a Kanban board across five stages, and ships three AI tools — resume analyzer, cover-letter generator, match scorer — that sharpen an application before it goes out. It is a full stack app: a Next.js 16 App Router frontend on a FastAPI backend with PostgreSQL and Redis, real accounts with a one-click demo, and AI features powered by Claude with a built-in fallback, so the demo works with or without an API key.

## Product Tour

### Landing — AI-matched pitch, live product preview

<p align="center">
  <img src="docs/assets/screenshot-landing.png" width="800" alt="JobFlow AI landing page — hero, tagline, and a live preview of the dashboard" />
</p>

### Find Jobs — search, multi-facet filters, AI match scores

<p align="center">
  <img src="docs/assets/screenshot-jobs.png" width="800" alt="Job board with search, filters sidebar, and a grid of scored job cards" />
</p>

### Job Detail — full breakdown, "why you match", one-click apply

<p align="center">
  <img src="docs/assets/screenshot-job-detail.png" width="800" alt="Job detail page showing responsibilities, requirements, and a match-reasoning sidebar" />
</p>

### Tracker — drag-and-drop Kanban across 5 stages

<p align="center">
  <img src="docs/assets/screenshot-dashboard.png" width="800" alt="Application tracker with stat cards and a 5-column Kanban board" />
</p>

### Analytics — dependency-free SVG charts

<p align="center">
  <img src="docs/assets/screenshot-analytics.png" width="800" alt="Analytics view with response/interview/offer rate cards and an animated area chart" />
</p>

### AI Tools — resume analyzer, cover letter generator, match scorer

<p align="center">
  <img src="docs/assets/screenshot-ai-tools.png" width="800" alt="AI workspace with resume analyzer, cover letter, and match scorer tools" />
</p>

## Architecture

```mermaid
flowchart TD
    subgraph ROUTES["app/ — Next.js Routes (App Router)"]
        direction LR
        R_HOME["/"]
        R_JOBS["/jobs"]
        R_JOB["/jobs/[id]"]
        R_DASH["/dashboard"]
        R_ANALYTICS["/dashboard/analytics"]
        R_AI["/ai-tools"]
    end

    subgraph FEATURES["features/ — Business Domains"]
        direction LR
        F_MARKETING["marketing"]
        F_JOBS["jobs"]
        F_APPS["applications"]
        F_ANALYTICS["analytics"]
        F_AI["ai-tools"]
    end

    subgraph SHARED["shared/"]
        direction LR
        UI["ui/<br/>CVA primitives<br/>Button · Card · Badge · Select"]
        API["lib/api-client.ts<br/>typed client, SSE reader"]
    end

    subgraph BACKEND["backend/ — FastAPI"]
        direction LR
        ROUTERS["routers<br/>auth · jobs · applications · analytics · ai"]
        PG[("PostgreSQL<br/>users · jobs · applications · events")]
        REDIS[("Redis<br/>rate limits")]
        CLAUDE["Claude API<br/>with local fallback"]
    end

    R_HOME --> F_MARKETING
    R_JOBS --> F_JOBS
    R_JOB --> F_JOBS
    R_DASH --> F_APPS
    R_ANALYTICS --> F_ANALYTICS
    R_AI --> F_AI

    F_MARKETING -.->|uses| UI
    F_JOBS -.->|uses| UI
    F_APPS -.->|uses| UI
    F_ANALYTICS -.->|uses| UI
    F_AI -.->|uses| UI

    F_JOBS -->|api.jobs.*| API
    F_APPS -->|api.applications.*| API
    F_ANALYTICS -->|api.analytics.*| API
    F_AI -->|api.ai.*| API

    API -->|"/api/* rewrite, session cookie"| ROUTERS
    ROUTERS --> PG
    ROUTERS --> REDIS
    ROUTERS -->|structured output, streaming| CLAUDE

    classDef route fill:#111111,stroke:#111111,color:#ffffff
    classDef feature fill:#E63329,stroke:#111111,color:#ffffff
    classDef shared fill:#F7F4ED,stroke:#111111,color:#111111
    classDef backend fill:#FFFFFF,stroke:#111111,color:#111111

    class R_HOME,R_JOBS,R_JOB,R_DASH,R_ANALYTICS,R_AI route
    class F_MARKETING,F_JOBS,F_APPS,F_ANALYTICS,F_AI feature
    class UI,API shared
    class ROUTERS,PG,REDIS,CLAUDE backend
```

**Reading the diagram:** solid arrows are runtime data calls (a feature's hook calling into the API client, the API client calling the FastAPI backend through the `/api` rewrite); dotted arrows are compile-time UI composition (a feature rendering shared primitives). Nothing ever calls "up" or sideways across features — data and UI both flow one direction, top to bottom.

1. **Routes** (`app/`) are thin — they compose feature components and own Next.js concerns only: `generateMetadata`, async `params`, loading/error boundaries. `proxy.ts` sends signed-out visitors to `/login` before a protected route renders.
2. **Features** (`features/*`) own a business domain end to end: components and hooks. Each exposes a single public `index.ts` barrel; features never import from another feature.
3. **The API client** (`shared/lib/api-client.ts`) is the only thing any hook talks to. In the browser it calls same-origin `/api/*`, which Next.js rewrites to the backend, so the httpOnly session cookie stays first-party. Server components use `getServerApi()`, the same client with the visitor's cookies forwarded. It turns a 409 into a `ConflictError` carrying the server's copy and parses the cover letter's SSE stream.
4. **Shared UI** (`shared/ui/*`) is a small set of `class-variance-authority`–driven primitives that every feature composes, keeping the neo-brutalist look (sharp corners, hard borders, offset shadows) consistent everywhere.
5. **The backend** (`backend/`) is FastAPI with async SQLAlchemy on PostgreSQL, Alembic migrations, Redis rate limits and Claude for the AI tools. See [Backend](#backend).

## Design System

JobFlow doesn't use a typical dark SaaS palette — it's **"Editorial Luxe / Neo-Brutalist"**: warm paper background, near-black ink, a single vermillion accent, hard 1px borders, offset drop-shadows, and zero border-radius everywhere.

| Token | Value | Role |
| --- | --- | --- |
| `--background` | `#F7F4ED` warm paper | Page background |
| `--foreground` | near-black ink | Body text, borders |
| `--accent` | `#E63329` vermillion | The one accent color — CTAs, scores, highlights |
| `--radius` | `0rem` | Sharp corners everywhere, no rounding |

All tokens are raw HSL channels defined once on `:root` in `src/app/globals.css` and consumed by Tailwind v4 via `@theme inline` — re-theming the entire app is a matter of swapping variable values, not hunting through component files.

## Folder Structure

Feature-based structure with strict boundaries (`features/` → `shared/`, never feature → feature):

```
jobflow-ai/
├── src/
│   ├── proxy.ts                   # sends signed-out visitors to /login
│   ├── app/                       # Routes only (App Router)
│   │   ├── page.tsx                 # / — marketing landing
│   │   ├── login/page.tsx           # /login — sign in, sign up, demo
│   │   ├── jobs/
│   │   │   ├── page.tsx              # /jobs — board
│   │   │   └── [id]/
│   │   │       ├── page.tsx           # /jobs/[id] — detail, rendered per user
│   │   │       └── loading.tsx
│   │   ├── dashboard/
│   │   │   ├── layout.tsx            # shared tracker/analytics sub-nav
│   │   │   ├── page.tsx              # /dashboard — Kanban tracker
│   │   │   └── analytics/page.tsx    # /dashboard/analytics
│   │   └── ai-tools/page.tsx        # /ai-tools — AI workspace
│   │
│   ├── features/                  # Business domains, each with a public index.ts
│   │   ├── marketing/                # hero, features, stats, testimonials, CTA
│   │   ├── jobs/                     # board, card, filters, detail, useJobs
│   │   ├── applications/             # Kanban board, stat cards, useApplications
│   │   ├── analytics/                # SVG chart primitives + analytics view
│   │   ├── auth/                     # auth panel, useSession
│   │   └── ai-tools/                 # resume / cover-letter / match tools
│   │
│   ├── shared/
│   │   ├── ui/                       # CVA-based primitives (Button, Badge, Card, Select…)
│   │   ├── layout/                   # Navbar, Footer, BackgroundFX, SubNav
│   │   ├── lib/                      # api-client, server-api, SSE reader, analytics
│   │   ├── hooks/                    # useDebouncedValue
│   │   ├── types/                    # cross-cutting domain entities
│   │   └── utils/                    # cn(), formatters
│   │
│   └── config/                    # site + navigation config
│
├── backend/                       # FastAPI service (see Backend)
│   ├── app/                          # routers, services, models, schemas
│   ├── alembic/                      # migrations
│   └── tests/                        # pytest against real Postgres and Redis
├── e2e/                           # Playwright end-to-end tests
├── ops/                           # Prometheus and Grafana config
├── .github/workflows/ci.yml       # CI
├── docker-compose.yml             # local Postgres, Redis, API
├── render.yaml                    # API deploy blueprint
├── public/                        # static assets
└── docs/assets/                   # README screenshots
```

**Key decisions**
- **Centralized data layer** — components never fetch directly. Feature hooks call a single typed `api` client (`shared/lib/api-client.ts`); the switch from the original mock to the real backend changed that file, not the components.
- **Same-origin API** — the browser only talks to its own origin; Next.js rewrites `/api/*` to FastAPI, so no third-party cookies and no CORS in production.
- **Optimistic UI with conflict detection** — tracker moves update at once and save with the card's version; a stale version returns 409 with the current record, which replaces the card.
- **Design tokens as CSS variables** — semantic colors (each paired with a `-foreground`) defined as HSL channels on `:root`, consumed by Tailwind v4 via `@theme inline`.
- **CVA variants** for type-safe component APIs that extend native HTML attributes.
- **Custom SVG charts** — no charting dependency; full control over the editorial aesthetic and animation.

## Run locally

You need Node 24, [uv](https://docs.astral.sh/uv/), and Docker (or a local PostgreSQL and Redis).

```bash
docker compose up --build -d    # Postgres, Redis and the API on http://localhost:8000
npm install
npm run dev                     # http://localhost:3000, then click "Try the demo"
```

To work on the backend directly:

```bash
docker compose up -d postgres redis
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head && uv run python -m app.seed
uv run uvicorn app.main:app --reload    # API docs at http://localhost:8000/docs
```

Without `ANTHROPIC_API_KEY` the AI tools answer from the built-in fallback; set it in `backend/.env` to use Claude.

```bash
npm run lint && npm run typecheck && npm test    # frontend checks and unit tests
npm run test:e2e                                 # Playwright, starts the API and a production build
cd backend && uv run pytest                      # backend tests
docker compose --profile observability up -d     # Prometheus :9090, Grafana :3001
```

## Backend

| Area | How it works |
| --- | --- |
| API | FastAPI with Pydantic models; responses use camelCase to match the TypeScript types |
| Data | PostgreSQL through async SQLAlchemy 2; schema managed by Alembic; CI fails if models and migrations drift |
| Auth | Email and password (Argon2 hashes), a signed JWT in an httpOnly, SameSite cookie. "Try the demo" creates a private seeded account that is deleted after 24 hours |
| Applications | Idempotent create; every update carries a `version`, and a stale one returns 409 with the current record; each stage change is written to an event timeline |
| Analytics | Computed in SQL from the user's applications and events: weekly activity, funnel, work-mode split, top unapplied matches |
| AI | Resume analysis and match scoring use Claude structured output validated by Pydantic; the cover letter streams over SSE. If no key is set or a call fails, a local heuristic answers and the UI says so. Every call is logged with model, tokens and latency |
| Protection | Redis rate limits on sign-in, demo creation and AI calls; user text sent to the model is fenced as data |
| Observability | structlog JSON logs with request ids, Prometheus metrics at `/metrics`, optional Sentry and OpenTelemetry tracing |

## Testing and CI

- **Backend:** 36 pytest tests against real PostgreSQL and Redis, including auth, filters, 409 conflicts, cross-user access, rate limits, and the Claude path with a fake client.
- **Frontend:** Vitest and React Testing Library for the SSE parser, API client errors, optimistic tracker moves and the apply button.
- **End to end:** Playwright drives a production build against the real API: sign-in redirect, demo account, moving a card and reloading, search, resume analysis, the streamed cover letter, sign up and sign out.
- **CI** (`.github/workflows/ci.yml`) runs all of it on every pull request, then builds the API image and pushes it to GHCR from `main`.

## Deploy

- **Frontend:** Vercel. Set `BACKEND_URL` to the API's URL; optional `NEXT_PUBLIC_SENTRY_DSN` and `NEXT_PUBLIC_POSTHOG_KEY`.
- **API:** any container host. `render.yaml` deploys it on Render once CI passes; the container runs migrations and seeds the job catalogue on start.
- **Database and cache:** any PostgreSQL and Redis, for example Neon and Upstash. Hosted `postgresql://...?sslmode=require` URLs are accepted as they are.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Framework | Next.js 16 (App Router), React 19, TypeScript 5 |
| Styling | Tailwind CSS v4 — zero config file, tokens via `@theme inline` |
| Animation | `motion` (Framer Motion) |
| Components | `class-variance-authority` + `tailwind-merge` |
| Icons | `lucide-react` |
| Backend | Python 3.13, FastAPI, Pydantic, async SQLAlchemy, Alembic |
| Data | PostgreSQL, Redis |
| AI | Claude via the Anthropic SDK (structured output, SSE streaming), local fallback |
| Testing | Pytest, Vitest, React Testing Library, Playwright |
| Observability | Sentry, PostHog, Prometheus, Grafana, OpenTelemetry, structlog |
| Delivery | Docker, Docker Compose, GitHub Actions, GHCR, Vercel, Render |

## What's Inside

| Route | Description |
| --- | --- |
| `/` | Marketing landing — animated hero with product preview, feature grid, animated stat counters, how-it-works, testimonials, CTA |
| `/jobs` | Job board — live debounced search, multi-facet filters, sort, animated grid, AI match scores, loading skeletons & empty state |
| `/jobs/[id]` | Job detail — full role breakdown, "why you match" AI panel, one-click apply and save, saved to your tracker, similar roles |
| `/login` | Sign in, create an account, or try the demo in one click |
| `/dashboard` | Application tracker — drag-and-drop Kanban across 5 stages (or a stage menu on each card), saved with conflict detection |
| `/dashboard/analytics` | Analytics — custom dependency-free SVG charts (animated area, donut, funnel) with hover readouts |
| `/ai-tools` | AI workspace — resume analyzer (scored), cover-letter generator (streamed from the API), and match scorer, powered by Claude |
