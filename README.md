# MealRelay

MealRelay is a voice-first food rescue coordination platform for India. It connects food providers, NGOs, community kitchens, and volunteers so surplus food can reach local communities.

This repository includes Modules 0–5 and the Module 6 integration and hackathon-readiness work: a persisted end-to-end rescue lifecycle test, an optional isolated PostgreSQL integration workflow, a voice-recognition timeout, and a demo runbook. Demo provider, recipient, volunteer and admin views are prototype-only; the app does not implement production authentication. Browser speech recognition uses the Web Speech API when available and always has a manual entry path.

## Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router, Axios
- Backend: Python, FastAPI, Pydantic Settings, SQLAlchemy 2, Alembic
- Database: PostgreSQL (Docker Compose for local development)

## Prerequisites

- Node.js 20.19+ (or 22.12+) and npm
- Python 3.11+
- Docker with the Compose plugin
- A browser with Web Speech API speech recognition for voice entry; availability and language coverage vary by browser. Manual entry works without it.

## Start the complete app with Docker

With Docker and the Compose plugin installed, run this from the repository root:

```powershell
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). Compose builds the production React app, serves it through Nginx, forwards `/api/` requests to FastAPI, and waits for PostgreSQL to become healthy before the backend starts. The backend applies all Alembic migrations automatically before serving requests. PostgreSQL data persists in the `mealrelay-postgres-data` volume. No `.env` file or third-party API key is needed for this local Docker setup; Compose supplies development-only defaults. Stop the services with `Ctrl+C`, then run `docker compose down` to remove the containers while keeping database data. To also remove persisted database data, run `docker compose down --volumes`.

## Environment setup

For the optional local development setup below, copy the root `.env.example` to `.env`, then change the local PostgreSQL password and keep it in sync with `DATABASE_URL`. `.env` is ignored by Git. Backend settings load this file; Vite reads it from the repository root. This file is not required for the Docker startup above.

```powershell
Copy-Item .env.example .env
```

## Start PostgreSQL

```powershell
docker compose up -d db
```

PostgreSQL is exposed on port 5432 by default and persists data in a named Docker volume. Stop it with `docker compose down`.

## Run the backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
alembic upgrade head
python -m app
```

On macOS/Linux, activate with `source .venv/bin/activate`. The migrations create the labeled demo provider and sample donations, plus four fictional demo recipients. Swagger UI is at [http://localhost:8000/docs](http://localhost:8000/docs), and the API health endpoint is [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health).

## Run the frontend

In another terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) and select **Provider**. Use **Donate surplus food** to start the voice flow or type the details manually. The provider dashboard refreshes records from PostgreSQL. The API base URL defaults to `http://localhost:8000/api/v1`; override it with `VITE_API_BASE_URL` before starting Vite.

To demonstrate the NGO portal, select **NGO & kitchens** in the sidebar. The clearly labeled demo selector switches among seeded recipient organisations. Each selection loads that recipient's allocations, history, availability and reserved capacity. Offers can be accepted or declined, and profile settings can be edited. The portal refreshes every 30 seconds; this selector is not an authentication boundary.

To demonstrate pickup coordination, select **Volunteer** in the sidebar. Choose a demo volunteer, confirm their location, then claim an accepted nearby pickup. The provider portal shows its provider handover code; after verification, the NGO portal shows its separate delivery code. The volunteer enters each code at handover. OpenStreetMap location maps and navigation links appear where coordinates exist. Road route distance is not available and is not estimated.

To inspect network operations, select **Admin demo** in the sidebar. Choose a date period for impact trends, then open Donations for filtered, paginated records and lifecycle details; Providers, Recipients, Volunteers, and Operations show current network and issue signals. Reported impact uses completed allocation and pickup data rather than estimates.

## Checks

Frontend build and extraction tests:

```powershell
cd frontend
npm test
npm run build
```

Backend service/schema tests and migration SQL validation (from `backend/`, with the virtual environment active and `DATABASE_URL` set):

```powershell
python -m pytest -q
alembic upgrade head --sql
```

The backend tests use an in-memory SQLite database to exercise service behavior. The application and migration target PostgreSQL. Configure `ALLOCATION_ACCEPTANCE_TIMEOUT_MINUTES` and `ALLOCATION_EXPIRY_POLL_SECONDS` in `.env` to change the offer timeout and worker interval; defaults are 30 minutes and 30 seconds.

## API and setup reference

All endpoints use `/api/v1`. The provider and donation endpoints, request fields, response codes, and timestamp rules are documented in [docs/api-contract.md](docs/api-contract.md). System boundaries and prototype limitations are in [docs/architecture.md](docs/architecture.md).

## Rescue Relay demo

Create or edit a provider donation with pickup coordinates, then call `POST /api/v1/donations/{donation_id}/match` in Swagger to see ranked offers. Recipients can view their offers and accept or reject them. Unanswered offers expire and remaining meals are offered to other eligible recipients. The matching and reservation rules are described in [docs/database-schema.md](docs/database-schema.md).

The API and demo provider/recipient/volunteer endpoints are not authenticated. Portal selectors are for product demonstration only. For local non-Docker development, replace the `HANDOVER_CODE_SECRET` placeholder in `.env.example` with a unique random value of at least 32 characters; the backend refuses to start with the placeholder. Docker Compose provides a development-only secret automatically. Handover codes are prototype workflow checks and are not food-safety certification. Volunteer and NGO notices use polling rather than push. Allocation timeout processing runs inside one backend process; use a shared scheduler before running multiple API instances.

Admin endpoints are read-only but also unauthenticated in this prototype. Protect them with real role-based authentication before deployment. Impact definitions, including timestamp coverage for averages, are documented in [docs/api-contract.md](docs/api-contract.md).

## Hackathon demo and deployment

Follow [docs/hackathon-demo.md](docs/hackathon-demo.md) for a timed end-to-end walkthrough, voice/browser checks, troubleshooting, and deployment preparation. Before any public deployment, add authentication and role-based authorization to every mutation, demo selector, and admin endpoint; use a managed PostgreSQL database, a unique secret of at least 32 characters, and an explicit `BACKEND_CORS_ORIGINS` allowlist. Do not expose this unauthenticated prototype to unrestricted public users. For Vercel, set `VITE_API_BASE_URL` to the deployed backend's `/api/v1` URL. For Render or a similar Python host, run `alembic upgrade head` as a release/pre-deploy step and start with `python -m app`; configure the managed database URL and environment variables in the host's secret settings. No provider-specific deployment files or live deployment have been created or verified.

### Optional PostgreSQL integration test

The default backend suite uses isolated in-memory SQLite for fast service tests. To run the full workflow against PostgreSQL, provision a dedicated, empty test database with a name beginning `mealrelay_test_`, point `MEALRELAY_TEST_DATABASE_URL` at it, and apply migrations first. The integration fixture checks the database name and exact migration revision before writing uniquely named demo records; it never drops tables or truncates data.

```powershell
# From backend/, with the project environment activated
$env:MEALRELAY_TEST_DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/mealrelay_test_local"
$env:DATABASE_URL = $env:MEALRELAY_TEST_DATABASE_URL
alembic upgrade head
python -m pytest -m postgresql -q
```

Only point this setting to a database dedicated to these tests. PostgreSQL row-lock behavior and real browser microphone behavior require environment-specific verification; see the demo runbook for the checklist.
