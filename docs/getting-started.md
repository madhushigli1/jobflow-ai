# Getting Started

## Prerequisites

- Node.js 24+ and npm
- [uv](https://docs.astral.sh/uv/) for the Python backend
- Docker, or a local PostgreSQL and Redis

## Install

```bash
npm install
cd backend && uv sync && cp .env.example .env && cd ..
```

## Run

```bash
docker compose up --build -d    # Postgres, Redis, and the API on :8000
npm run dev                     # http://localhost:3000, then "Try the demo"
```

The frontend reads `BACKEND_URL` (default `http://localhost:8000`). The API
runs migrations and seeds the job catalogue when its container starts. Without
`ANTHROPIC_API_KEY` in `backend/.env`, the AI tools use the built-in fallback.

## Other scripts

```bash
npm run build       # production build
npm run start       # serve the production build
npm run lint        # eslint
npm run typecheck   # tsc
npm test            # Vitest unit tests
npm run test:e2e    # Playwright against the real API
cd backend && uv run pytest && uv run ruff check .
```

## Changing the database

Edit `backend/app/models.py`, then generate and review a migration:

```bash
cd backend
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

CI runs `alembic check`, so a model change without a migration fails the build.

## Adding a new feature

The codebase enforces one rule strictly: `features/*` never import from another
feature. Everything a feature needs from outside its own folder comes from
`shared/`.

1. Create `src/features/<name>/` with `components/`, and `hooks/` or `lib/` as needed.
2. If the feature needs data, add an endpoint under `backend/app/routers/` and a
   matching method to `src/shared/lib/api-client.ts`. Components never call
   `fetch` directly.
3. Export the feature's public surface from a single `src/features/<name>/index.ts`
   barrel. Nothing outside the feature should import a path deeper than that barrel.
4. Wire it up from `src/app/<route>/page.tsx` — routes stay thin and only compose
   feature components plus Next.js-specific concerns (metadata, params, loading/error
   boundaries).
5. Reuse `shared/ui/*` primitives for anything visual instead of writing new base
   components, to keep the neo-brutalist look consistent.

## Adding a new route

Routes live under `src/app/` and map 1:1 to URL paths via the App Router's
file-based routing. A route file should stay a thin composition layer — business
logic and markup belong in the feature it renders, not in `page.tsx` itself.

