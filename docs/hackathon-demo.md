# MealRelay Hackathon Demo and Readiness Notes

## What to show

MealRelay coordinates surplus meals from a provider through an NGO/community kitchen and volunteer, and records a delivery only after recipient handover verification. The demo shows the provider voice/manual entry, capacity-aware allocation offers, NGO response, volunteer pickup, separate provider and recipient codes, and the admin's delivered-meal reporting. The application is a prototype: its role selectors and APIs are unauthenticated and must only be used in a controlled demonstration environment.

## Start locally

Follow the root README environment instructions. Start PostgreSQL with `docker compose up -d db`, apply migrations from `backend/` using `alembic upgrade head`, start the API using `python -m app`, and start Vite from `frontend/` using `npm run dev`. Confirm `GET http://localhost:8000/api/v1/health` returns `200` and `{"status":"ok","database":"connected"}`. Open `http://localhost:5173`; Swagger UI is at `http://localhost:8000/docs`.

The migration history seeds a clearly named demo provider, recipients, and volunteers. Portal selectors are demo conveniences rather than user accounts. The app uses PostgreSQL in normal operation; SQLite is used only by the fast automated service test suite.

## Suggested walkthrough (5–7 minutes)

1. Open **Provider** and start a donation. Choose English (India), Tamil, or Hindi, speak a short food/quantity/time description, and show the transcript and editable review. If speech recognition is unavailable, denied, or times out, use manual entry. Confirm the donation only after reviewing it.
2. Ensure the donation uses meal units and has pickup coordinates. Use the provider matching action (or `POST /api/v1/donations/{id}/match` in Swagger). The matching engine offers meals to eligible recipients within their configured remaining capacity.
3. Open **NGO & kitchens**, select a seeded demo kitchen, and accept or reject an offer. Rejection/expiry releases reserved capacity and the backend may create a fallback offer. Acceptance alone does not mark food delivered.
4. Open **Volunteer**, choose a demo volunteer, and claim the accepted pickup. Move the task to arrival. A duplicate claim is rejected by the API.
5. In **Provider**, retrieve the provider-side pickup view and share the pickup code with the demo volunteer. Verify collection. In the selected NGO view, retrieve the recipient-side pickup view and share its distinct delivery code. Verify delivery. A wrong code must be rejected; the volunteer API response does not contain either code.
6. Open **Admin demo** and show the delivered-meal total and donation lifecycle. Split allocations contribute their delivered quantities once each; offers and accepted pickups are not counted as delivered impact.

For a deterministic persisted service-boundary version of the full flow, run `python -m pytest tests/test_module6_e2e.py -q` from `backend/`. The test creates a 100-meal donation and four isolated recipients with capacities 40, 35, 25, and 30, exercises rejection/fallback, claims, both verification codes, and checks final analytics and event history. Test-created rows use unique names and do not delete or truncate records.

## Voice and browser checklist

Browser speech support depends on browser, operating system, network, and recognition-language availability. The repository's tests cover deterministic English/Tamil/Hindi extraction and missing/ambiguous fields; they do not emulate microphone hardware or browser speech services. Do not promise universal recognition support.

- Try English (India), Tamil, and Hindi in the target demonstration browser; verify transcript text appears and fields can be edited before confirmation.
- Deny microphone permission and confirm the error explains manual entry. Then allow permission and retry.
- Test a browser without `SpeechRecognition`/`webkitSpeechRecognition`; the manual donation form should remain available.
- Remain silent and confirm the no-speech message. Leave recognition open and confirm the 15-second timeout offers retry/manual entry.
- Speak an incomplete or misheard description; check that missing information is requested, and correct the review form before submitting.
- Confirm no API donation is created until the user submits the reviewed form.

Use a secure browser context (localhost is generally treated as secure) and check microphone permissions and connectivity before the live demonstration. Wispr Flow is not a MealRelay runtime dependency.

## Maps and locations

OpenStreetMap embeds and navigation links depend on valid coordinates and network access. Missing or out-of-range coordinates render a fallback; the interface does not fabricate road distance or arrival time. Direct-distance filtering is a Haversine estimate, not a route estimate.

## Verification available in this repository

From `frontend/`, run `npm test` and `npm run build`. From `backend/` with the Python dependencies installed, run `python -m pytest -q`, `python -m compileall -q app tests`, and `alembic upgrade head --sql` (offline SQL generation). The PostgreSQL workflow below requires a real dedicated database and is separate from SQLite tests.

### Isolated PostgreSQL workflow

Provision a dedicated database whose name starts with `mealrelay_test_`, set `MEALRELAY_TEST_DATABASE_URL` to its connection URL, and apply the current migrations to that database before running the test. The test refuses non-PostgreSQL URLs or database names without this prefix, checks the current Alembic revision, uses unique rows, and performs no schema cleanup. Run from `backend/`:

```powershell
$env:MEALRELAY_TEST_DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@HOST:5432/mealrelay_test_local"
$env:DATABASE_URL = $env:MEALRELAY_TEST_DATABASE_URL
alembic upgrade head
python -m pytest -m postgresql -q
```

This integration test exercises PostgreSQL persistence and constraints through the rescue workflow. Run it against the exact disposable database named in the environment variable; never point it at a developer or production database. A successful run does not by itself prove multi-process scheduling or every concurrent transaction interleaving.

## Deployment preparation and limits

- **Frontend:** a Vercel build uses the `frontend/` directory and `npm run build`; set `VITE_API_BASE_URL` to the backend's public `/api/v1` URL. Configure the backend's explicit CORS allowlist to include the deployed frontend origin.
- **Backend:** Render or an equivalent Python service can install `backend/requirements.txt`, run `alembic upgrade head` as a release step, then start with `python -m app`. Set `DATABASE_URL`, a unique `HANDOVER_CODE_SECRET` (32+ random characters), explicit `BACKEND_CORS_ORIGINS`, and operational timeout settings in the host's secret/configuration panel.
- **Database:** use managed PostgreSQL with backups, restricted network access, TLS where available, and credentials kept in the host's secret store.
- **Before public access:** implement authentication and role-based authorization for provider, NGO, volunteer, and admin operations; remove or secure demo selectors and mutation endpoints; review rate limits, audit/privacy needs, and secret rotation. CORS does not replace authorization. Admin routes are read-only but are currently unauthenticated. The expiry scheduler runs in each API process; use one scheduler or a shared job system when scaling beyond one instance.

No cloud deployment, browser microphone session, or live PostgreSQL run is represented as completed unless verified separately in that environment.
