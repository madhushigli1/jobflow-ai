# Folder Structure

```
jobflow-ai/
├── src/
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
├── backend/                       # FastAPI service
│   ├── app/routers/                  # HTTP endpoints only
│   ├── app/services/                 # queries, business rules, Claude + fallback
│   ├── app/models.py                 # SQLAlchemy tables
│   ├── app/schemas.py                # Pydantic request and response shapes
│   ├── alembic/                      # migrations
│   └── tests/                        # pytest against Postgres and Redis
├── e2e/                           # Playwright end-to-end tests
└── ops/                           # Prometheus and Grafana config
│
├── public/                        # static assets
└── docs/                          # this documentation + README screenshots
```

## Why it's shaped this way

**`app/` stays thin.** Route files own only what Next.js requires of them —
`generateMetadata`, async `params`, loading/error
boundaries — and otherwise just render a feature component. This keeps routing
concerns and business logic from tangling together, and means a feature can be
tested or reused without spinning up the router.

**`features/` is isolated per domain.** Each folder under `features/` owns one
business domain end to end — its components and hooks — and exposes a single public `index.ts` barrel. The rule that
makes this pay off: **features never import from another feature.** Anything
shared crosses through `shared/` instead, so a feature can be deleted or
rewritten without hunting for cross-feature imports.

**`shared/` is the only place that fans out.** `shared/ui` (visual primitives),
`shared/lib` (the API client), `shared/hooks`, `shared/types`, and
`shared/utils` are the sole dependencies every feature is allowed to reach for
outside itself. See [`architecture.md`](./architecture.md) for how data flows
through this layer.
