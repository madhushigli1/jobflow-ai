# Architecture

JobFlow AI is a Next.js 16 frontend on a FastAPI backend. The browser talks
only to its own origin: Next.js rewrites `/api/*` to the backend, which stores
data in PostgreSQL, rate-limits with Redis, and calls Claude for the AI tools.

## Data flow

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

**Reading the diagram:** solid arrows are runtime data calls (a feature's hook
calling into the API client, the API client calling the backend); dotted
arrows are compile-time UI composition (a feature rendering shared
primitives). Nothing ever calls "up" or sideways across features — data and
UI both flow one direction, top to bottom.

## Layers

1. **Routes** (`app/`) are thin — they compose feature components and own
   Next.js concerns only: `generateMetadata`, async `params`, loading/error
   boundaries. `proxy.ts` sends signed-out visitors to `/login` first.
2. **Features** (`features/*`) own a business domain end to end: components,
   and hooks. Each exposes a single public
   `index.ts` barrel; features never import from another feature.
3. **The API client** (`shared/lib/api-client.ts`) is the only thing any hook
   talks to. In the browser it calls same-origin `/api/*`, so the httpOnly
   session cookie stays first-party; server components use `getServerApi()`,
   the same client with the visitor's cookies forwarded. A 409 becomes a
   `ConflictError` carrying the server's copy of the record.
4. **Shared UI** (`shared/ui/*`) is a small set of `class-variance-authority`–
   driven primitives that every feature composes, keeping the neo-brutalist
   look (sharp corners, hard borders, offset shadows) consistent everywhere.
5. **The backend** (`backend/app/`) splits into `routers/` (HTTP only),
   `services/` (queries and business rules), `models.py` (SQLAlchemy tables),
   and `schemas.py` (Pydantic request and response shapes). Migrations live in
   `backend/alembic/`.

## Key flows

- **Moving a tracker card:** the board updates at once, then sends
  `PATCH /api/applications/{id}` with the card's `version`. The update only
  applies if the version still matches; otherwise the API returns 409 with the
  current record and the card shows it. A failed save puts the card back.
- **Cover letter:** `POST /api/ai/cover-letter` returns `text/event-stream`
  frames (`delta`, then `done` or `error`). The client buffers bytes until a
  blank line ends each event, so frames split across network chunks still parse.
- **AI fallback:** with no `ANTHROPIC_API_KEY`, or when a Claude call fails
  before any output, a local heuristic answers and the response says
  `source: "fallback"`, which the UI shows.

See [`folder-structure.md`](./folder-structure.md) for the full directory
layout and [`design-system.md`](./design-system.md) for the visual language
these layers render with.
