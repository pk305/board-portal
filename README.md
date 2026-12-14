# Acentria Group Board Portal

Secure portal for the boards and committees of the Acentria Group: meetings and
agendas, board papers, minutes, resolutions and voting, compliance registers,
risk and capital reporting, board evaluations and a hash-chained audit trail.

The requirements live in [`docs/md/`](docs/md/) (PDF editions in
[`docs/pdf/V001/`](docs/pdf/V001/)). What the code does not yet meet is listed in
[`docs/gap-analysis-2026-12-11.md`](docs/gap-analysis-2026-12-11.md).

## Documents

| No. | Document | Covers |
| --- | --- | --- |
| 01 | [Project Scope and Objectives](docs/md/01%20Project%20Scope%20and%20Objectives.md) | Scope, objectives, quality targets, risks |
| 02 | [Project Modules](docs/md/02%20Project%20Modules.md) | Modules M01-M11 and their rules |
| 03 | [System Workflow](docs/md/03%20System%20Workflow.md) | Workflows and maker-checker controls |
| 04 | [System Architecture](docs/md/04%20System%20Architecture.md) | Principles (P1-P8), deployment, hosting in Kenya, security, recovery |
| 05 | [Technology Stack](docs/md/05%20Technology%20Stack.md) | Components, versions, licence and version policies, CI pipeline |
| 06 | [Implementation Plan](docs/md/06%20Implementation%20Plan.md) | Phases, testing and go-live |
| - | [Gap analysis, 11 December 2026](docs/gap-analysis-2026-12-11.md) | Open decisions (Q1-Q12) and known gaps |

## Stack

Versions are the ones locked in `backend/uv.lock` and `frontend/pnpm-lock.yaml`;
document 05 sets the allowed ranges and the support policy.

| Layer | Components |
| --- | --- |
| API | Python 3.15, Django 6.1, Strawberry GraphQL 0.345 + strawberry-graphql-django, PyJWT, pyotp, argon2-cffi, Gunicorn |
| Background jobs | Celery 5.7 with Redis 8 as the queue |
| Data | PostgreSQL 16; S3-compatible object storage for papers (pypdf and ReportLab for watermarks and PDFs) |
| Web | Next.js 16.5 (standalone server), React 19.3, Apollo Client 4.3, GraphQL Code Generator, Tailwind CSS 4.3, Radix UI, ESLint 9; TypeScript side by side: 7 (`@typescript/native`) for `pnpm typecheck`, 6 (`typescript`) for typescript-eslint and the Next.js build |
| Tooling | uv (Python, the only Python package manager), pnpm (version pinned by `packageManager` in `frontend/package.json`), Node.js 26 LTS, Docker Engine and Compose |

## Architecture

Five runtime parts, the same container images in every environment (document 04):

- **web** - Next.js server. Renders the pages and keeps the refresh token in an
  HTTP-only cookie on the portal's own address. It reads its URLs at run time
  (`PUBLIC_API_URL`, `PUBLIC_STORAGE_URL` and `GRAPHQL_INTERNAL_URL` are
  required in production and the server exits without them; `PUBLIC_GRAPHQL_URL`
  defaults to `${PUBLIC_API_URL}/graphql/`), so one build serves every environment.
- **api** - Django with one GraphQL endpoint (`/graphql/`). Applies every
  access and business rule and writes the audit trail. `GET /health/` is
  liveness; `GET /ready/` also checks the database, Redis and object storage.
- **worker** and **beat** - Celery, from the API image: emails, reminders,
  overdue escalation and the nightly audit chain check.
- **PostgreSQL** - all structured records.
- **Object storage** - papers, encrypted at rest, served through 2-minute
  pre-signed links.

The GraphQL schema is the contract between web and API: Django exports it to
`backend/schema.graphql`, and the web app generates its types from that file.

## Local development

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js 26 with pnpm, a local
PostgreSQL 16 (the role needs `CREATEDB` for tests) and, to open papers, Docker
for the local object store.

```bash
# API (run make from backend/; `make` alone lists every target)
cd backend
make setup        # uv sync --locked into backend/.venv, copy .env.example, migrate, seed demo data
make dev          # http://127.0.0.1:8000/graphql/
make storage      # optional: local object store + bucket in Docker, so seeded papers open

# Web, in another terminal
cd frontend
cp .env.example .env.local
pnpm install --frozen-lockfile
pnpm dev          # http://127.0.0.1:3000
```

Useful `make` targets in `backend/`: `test`, `migrations-check`, `deploy-check`,
`audit`, `check` (what CI runs), `schema`, `seed`, `reseed`, `reset`, `worker`,
`beat`, `lock` and `upgrade` (change `uv.lock` after editing ranges in
`pyproject.toml`). Web scripts: `pnpm lint`, `pnpm typecheck`, `pnpm codegen`,
`pnpm build`.

Demo data: sign in as `cosec@demo.local` with `Demo-Board-2026!`. Every demo
login shares that password: `admin@`, `cosec@`, `asst.cosec@`, `chair@`,
`vicechair@`, `director1@` to `director6@`, `ceo@`, `cfo@`, `cro@`, `actuary@`,
`compliance@`, `cio@`, `auditor@`, `external.auditor@`, `observer@` (all
`@demo.local`). MFA is optional in development and enforced in production.
Demo and development data are synthetic only.

### GraphQL to TypeScript

1. Change a Django model, type or resolver.
2. Edit operations in `frontend/src/features/<feature>/data/*.graphql`.
3. `make schema` in `backend/`, then `pnpm codegen` in `frontend/`.
4. Commit `backend/schema.graphql` and the generated files
   (`src/gql/`, `src/features/**/__generated__/`); CI fails if they are stale.

## Docker Compose

`docker-compose.yml` runs the whole stack locally for development and test:
`db` (PostgreSQL 16), `redis` (Redis 8), `minio` (object storage) with
`minio-init` (bucket), `migrate`, `api`, `worker`, `beat` and `web`.

```bash
cp backend/.env.example backend/.env   # set DJANGO_SECRET_KEY, JWT_SIGNING_KEY, FIELD_ENCRYPTION_KEY
docker compose up --build
docker compose exec api python manage.py seed_demo --force   # optional demo data
```

- The API containers run `config.settings.prod`, which refuses weak or default
  secrets and the well-known MinIO keys. Credentials in the compose file are
  development-only values for synthetic data.
- Only the API (8000), web (3000) and object storage (9000, console 9001) are
  published, on `127.0.0.1` only. PostgreSQL and Redis are not published.
- Every image is pinned to a version and digest. The local object store is
  MinIO, pending open decision Q12 (Group Legal): MinIO is AGPL-3.0 and
  document 05 allows AGPL only for Redis.
- `make up`, `make logs` and `make down` in `backend/` drive the backend
  services. `make down` stops containers and never deletes volumes.

## Configuration

All settings come from environment variables; nothing secret is in the
repository or the images.

- API: [`backend/.env.example`](backend/.env.example) - secrets, database,
  Redis, object storage, SMTP (`EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`,
  `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL`), MFA and token
  lifetimes. Production refuses to start without `DJANGO_SECRET_KEY`,
  `JWT_SIGNING_KEY`, `FIELD_ENCRYPTION_KEY` and storage credentials. Storage
  endpoint and region have no defaults.
- Web: [`frontend/.env.example`](frontend/.env.example) - the runtime URLs above.

## Hosting

Personal data and board papers are stored and processed in Kenya (document 04,
principle P3). Production runs these containers in a Kenyan data centre with a
second Kenyan site for recovery, with database, object storage, Redis and SMTP
relay from that provider; the provider choice is open decision AD1. Any
service outside Kenya is a cross-border transfer that the Data Protection
Officer must assess and document first; the API refuses public-cloud storage
endpoints with no Kenyan region unless such a transfer is recorded. See
document 04, "Deployment architecture" and "Hosting location and data
protection", for TLS, WAF, backups, logging and recovery targets.

## Go-live data migration and backups

- Data migration (document 06, DL9 and DL16): the company secretariat fills in
  the CSV templates and runs a dry run, then the import, with
  `manage.py import_portal_data <folder> [--dry-run] --report out.csv`. The
  reconciliation report is what the Group Company Secretary signs off. Guide:
  [`docs/migration/README.md`](docs/migration/README.md).
- Backups and the quarterly restore test (recovery point 24 hours, recovery
  time 8 hours, audit chain verified after restore):
  [`ops/backup/RUNBOOK.md`](ops/backup/RUNBOOK.md).

## Accessibility and performance tests

Document 06 ("Testing and assurance") requires WCAG 2.2 level AA on core
journeys and pages under 3 seconds (papers under 5 seconds) for 95% of requests
on a 10 Mbps link (documents 01 and 04). Three automated suites guard them;
the formal week-7 test reports (DL13) still include manual screen-reader
checks and a staging load test.

- **API performance budgets** (`backend/apps/core/tests/test_performance.py`,
  part of `make test`). Seeds the demo data and runs every query the core
  screens send, read from `frontend/src/features/*/data/*.graphql`, as the
  company secretary and as a director. Fails on errors, on N+1 queries (the same
  SQL more than 5 times in one request), on more than 60 SQL queries, on more
  than 1 second of server time or on more than 256 KB of JSON. Known problems
  owned by other work are listed in `KNOWN_N_PLUS_ONE` (empty by gate G3).

  ```bash
  cd backend
  PERF_REPORT=1 uv run python manage.py test apps.core.tests.test_performance   # table of ms / SQL / bytes
  PERF_TRACE=1  uv run python manage.py test apps.core.tests.test_performance   # where repeated SQL comes from
  ```

- **Accessibility** (`frontend/e2e/a11y`, Playwright and axe-core). Signs in as
  the company secretary and a director and checks the WCAG 2.0 to 2.2 A and AA
  rules on the core journeys (sign-in, dashboard, meetings and board pack,
  papers, approvals, resolutions and voting, compliance, risk, evaluations,
  profile and MFA), plus the skip link and focus handling in dialogs. Known
  issues are listed in `frontend/e2e/a11y/known-issues.ts` (empty by gate G3).
  `pnpm lint` also applies the jsx-a11y recommended rules.
- **Page load** (`frontend/e2e/perf`). Times each core screen on an emulated
  10 Mbps link (30 ms round trip), from navigation until its data is shown;
  every sample must be under 3 seconds, and the first visit must transfer
  under 2.5 MB.

The browser suites need the seeded API and a production build of the web app
on their own ports, so they don't clash with `make dev` / `pnpm dev`:

```bash
# once: a separate database with demo data
createdb portal_e2e
cd backend
export DATABASE_URL=postgres://portal:<password>@localhost:5432/portal_e2e
uv run python manage.py migrate --noinput && uv run python manage.py seed_demo --no-files
CORS_ALLOWED_ORIGINS=http://127.0.0.1:3100 FRONTEND_URL=http://127.0.0.1:3100 MFA_REQUIRED=false \
  uv run python manage.py runserver 127.0.0.1:8100 --noreload

# another terminal
cd frontend
pnpm exec playwright install chromium        # once
pnpm build
PUBLIC_API_URL=http://127.0.0.1:8100 GRAPHQL_INTERNAL_URL=http://127.0.0.1:8100/graphql/ \
  PUBLIC_STORAGE_URL=http://127.0.0.1:9000 pnpm exec next start -p 3100 -H 127.0.0.1

# a third terminal
cd frontend
pnpm test:a11y      # or pnpm test:perf, or pnpm test:e2e for both
```

`pnpm build` writes `frontend/.next`, which a running `pnpm dev` also uses, so
stop the dev server first (or build in a copy of the tree). In CI the
**e2e** job does all of this against the PostgreSQL and Redis service
containers and uploads the Playwright reports.

Not automated yet: opening a paper within 5 seconds (needs object storage;
measure in staging) and load with many concurrent users (run a load test
against staging before go-live).

## CI and supply chain

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) follows the pipeline in
document 05:

- **API**: install with `uv sync --locked`, PostgreSQL 16 and Redis 8 service
  containers, system checks, migration check, test suite (with the API
  performance budgets), `check --deploy`
  with production settings, GraphQL schema drift check, `pip-audit` of the
  locked dependencies.
- **Web**: pnpm from `packageManager`, `pnpm install --frozen-lockfile`,
  code generation drift check, lint, type check, production build, `pnpm audit`
  (high and critical fail).
- **Accessibility and page load** (e2e): the API is migrated, seeded and
  started, and the web app is built and started. Then the Playwright suites
  run: axe-core WCAG 2.2 AA checks on the core journeys, and page timing on
  an emulated 10 Mbps link.
- **Licences**: `scripts/check_licences.py` checks every locked Python and
  JavaScript package against the allowed list.
- **Images** (on `main` and `v*` tags, after all checks pass): API and web
  images built once, pushed to GHCR, scanned with Trivy (critical findings
  fail), given an SPDX bill of materials (Syft) and signed with cosign
  keyless (GitHub OIDC), with the SBOM attached as a signed attestation.

Every third-party action is pinned to a commit SHA and every image to a
digest; "latest" is never used.

## Licence policy

Allowed licences are those in document 05, "Licence compliance", encoded in
[`ops/licence-allowlist.toml`](ops/licence-allowlist.toml): MIT, BSD, ISC,
Apache-2.0, PSF-2.0, MIT-CMU and the PostgreSQL Licence; LGPL-3.0 used
unchanged; AGPL-3.0 only for Redis, which runs unchanged as a separate
service. Any other licence needs Group Legal approval (TD2) and an entry in
[`ops/licence-exceptions.toml`](ops/licence-exceptions.toml). Run the check
locally with:

```bash
python3 scripts/check_licences.py   # after `make install` and `pnpm install`
```

## Project layout

```text
backend/            Django API (pyproject.toml, uv.lock, Makefile, Dockerfile)
  config/           settings (base, dev, prod), root schema, URLs, Celery
  apps/             accounts, entities, meetings, documents, resolutions, compliance,
                    risk, evaluations, audit, notifications, migration, core
  schema.graphql    exported GraphQL schema (input to web code generation)
frontend/           Next.js web app (package.json, pnpm-lock.yaml, Dockerfile)
  src/app/          routes: (auth) sign-in and MFA, (portal) screens, api/ session handlers
  src/features/     per-feature GraphQL operations and generated typed documents
  src/gql/          generated base types (do not edit)
docs/               requirements (md, pdf) and the gap analysis
ops/                licence allowed list and exceptions
scripts/            repository tooling (licence check)
```
# board-portal
