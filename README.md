# Job Search Assistant

Personal system for managing job discovery, canonical vacancies, source postings, applications, evidence-backed resumes, and interview scheduling.

## Status

- **Stages 0–2:** complete — repository discovery, candidate profile/CV drafts, FastAPI backend, PostgreSQL models, REST API, and Alembic migrations.
- **Stage 3:** implementation complete; PostgreSQL runtime validation pending.
- **Stage 4:** in progress — resume profiles, versioning, evidence-based adaptation, candidate facts, role profiles, job sources, and calendar planning foundations.
- **Stage 5:** not started — final verification.

PostgreSQL is the only supported database. SQLite is not used as a fallback, development database, or test database.

## Core capabilities

- Company and canonical vacancy management.
- Posting ingestion with exact matching, fuzzy review, source-identity deduplication, URL normalization, and conflict protection.
- Manual fuzzy-match confirmation and vacancy merge workflow.
- Application lifecycle, status history, duplicate protection, and explicit duplicate-application creation.
- Resume profiles, versions, candidate facts with evidence status, and gap analysis.
- Configurable interview planning rules: preparation time, same-topic spacing, different-topic spacing, and calendar conflict detection.
- Optional autonomous agent cycle with persisted runs, action policy, and a PostgreSQL notification queue (`/api/agent/status`, `/api/agent/run`).
- Configurable search profiles with include/exclude terms, location filters, minimum score, and CV-profile linkage (`/api/search-profiles`).
- Google Calendar OAuth provider with conflict checks and explicit event creation confirmation.
- Optional Playwright Djinni browser adapter using a dedicated persistent profile; it does not use the main Chrome profile and does not replace RSS discovery.

## Stack

Python 3.12+, FastAPI, SQLAlchemy 2, PostgreSQL 16, Alembic, Pydantic v2, httpx, pytest, and optional OpenTelemetry.

## Setup

Use the project virtual environment only:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Configure separate application and test databases:

```bash
export DATABASE_URL='postgresql+psycopg://job_search:job_search@localhost:5432/job_search_assistant'
export TEST_DATABASE_URL='postgresql+psycopg://job_search:job_search@localhost:5432/job_search_assistant_test'
```

`TEST_DATABASE_URL` must point to a dedicated database whose name ends with `_test`.

## Migrations and API

Schema changes are managed by Alembic:

```bash
.venv/bin/alembic upgrade head
```

Run the API:

```bash
.venv/bin/uvicorn app.main:app --reload
```

Swagger UI is available at `/docs` after signing in.

The project dashboard is available at `/`. It shows API health, current entities, ingestion results, verification status, and runtime observability state.

## Authentication

The deployment is single-user and protects every API route, `/docs`, and `/openapi.json` with a signed, HTTP-only session cookie. Public routes are limited to `/`, static assets, `/api/health`, and the auth endpoints.

Set the login in `.env` (the file is created/updated with mode `0600`):

```bash
.venv/bin/python scripts/set_password.py
```

The script writes `AUTH_USERNAME`, `AUTH_PASSWORD_HASH`, and, if missing, a random `AUTH_SESSION_SECRET`. Never commit `.env`; `.env.example` contains placeholders only.

Failed logins are throttled in memory. When `AUTH_USERNAME`, `AUTH_PASSWORD_HASH`, or `AUTH_SESSION_SECRET` is missing, protected routes fail closed with `503` instead of becoming public.

For a complete local stack, run `docker compose up --build`. The dashboard is then at `http://localhost:8000/`; Compose PostgreSQL is published on host port `55432` (the app uses `postgres:5432` internally), and Jaeger is at `http://localhost:16686`.

When enabled with `OTEL_ENABLED=true`, OpenTelemetry exports traces to Jaeger at `http://localhost:4317`; the Jaeger UI is available at `http://localhost:16686` when the Compose service is running.

Current migration chain:

```text
0001_core
  -> 0002_ingestion
  -> 0003_company_identity
  -> 0004_resume_management
  -> 0005_interview_calendar
```

## Tests

Tests require PostgreSQL and run migrations through `tests/conftest.py`:

```bash
TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/python -m pytest -q
```

The suite covers API workflows, vacancy deduplication and ingestion, fuzzy review, application protection, resume providers, calendar planning, and PostgreSQL concurrency. A skipped or unavailable integration test is not considered passed.

## Seed the five base resumes

The reviewed Markdown CV drafts are stored in `docs/resumes/`. Load them into PostgreSQL with:

```bash
.venv/bin/python scripts/seed_resume_profiles.py
```

The script reads existing CV files only; it does not invent skills, experience, metrics, or achievements.

## Project layout

```text
app/                  Application code and domain services
alembic/              PostgreSQL migrations
docs/candidate/       Candidate Profile and fact register
docs/resumes/         Five base CV drafts
scripts/              Data-loading utilities
tests/                API, unit, and PostgreSQL integration tests
```

## Current limitations

- DOU and Djinni public RSS discovery are connected; authenticated submission adapters are not connected yet.
- DOU polling is disabled by default until explicit automation consent is obtained (`DOU_AUTOMATION_CONSENT=true`).
- Google Calendar requires a Google Cloud OAuth client, `GOOGLE_CALENDAR_ENABLED=true`, and one browser consent flow. The client JSON and refresh token stay outside Git; connect via `/api/calendar/oauth/start`, then add planned interviews with explicit confirmation.
- No external LLM is connected. Matching is deterministic and evidence-based. An optional local Ollama provider is loopback-only, disabled by default, and may answer application questions only from confirmed candidate facts. It is the planned local model for the future authenticated submission workflow; it must not invent answers or make eligibility decisions.
- PostgreSQL Alembic runtime and concurrency validation require an accessible PostgreSQL server.
- Automated submission is policy-guarded and remains unavailable until a real, verified, authenticated platform adapter is connected and tested. The intended Djinni path is: RSS discovery → evidence-based CV/answer preparation → authenticated submit adapter → external confirmation. CAPTCHA bypass and mass browser automation are never attempted.

The single source of project requirements is [docs/codex_cv_sender_cpek.md](docs/codex_cv_sender_cpek.md).

## Djinni browser adapter

The browser adapter is disabled by default. It uses a dedicated persistent Playwright profile and never points at `/home/nik/.config/google-chrome`.

Install Playwright and its browser runtime in the environment that runs the adapter, set `DJINNI_BROWSER_ENABLED=true`, then perform the first visible login:

```bash
.venv/bin/python scripts/djinni_browser_login.py
```

The adapter exposes read-only account and job endpoints under `/api/djinni/browser/*`. Job ingestion is a separate explicit endpoint and passes through the existing `ingest_posting` deduplication path. CAPTCHA, MFA, bot protection, and changed protected flows raise an error; they are not bypassed. Form preparation never clicks submit, and actual submission remains guarded by explicit confirmation.

## Google Calendar

Enable the Google Calendar API in Google Cloud, create a Web application OAuth client, and add this exact redirect URI:

```text
https://career.jobplace.com.ua/api/calendar/oauth/callback
```

Place the downloaded client JSON at `.runtime/google-calendar/client-secrets.json`, set `GOOGLE_CALENDAR_ENABLED=true`, restart Compose, and open `/api/calendar/oauth/start` while signed in. The refresh token is written with mode `0600` to `.runtime/google-calendar/token.json`; only this Google Calendar directory is mounted into the app container. The dashboard shows the connection status and provides an explicit “Add to Google Calendar” action for each planned interview.

