# MealRelay Architecture

## Boundaries

The React/Vite frontend calls the versioned FastAPI API through the central Axios client configured by `VITE_API_BASE_URL`. The backend owns validation and persistence. PostgreSQL is accessed through SQLAlchemy 2 sessions; Alembic owns schema evolution.

```text
Browser (provider portal + Web Speech API) -> React services/Axios -> FastAPI /api/v1 -> services -> SQLAlchemy -> PostgreSQL
```

Role screens live in `frontend/src/pages/{Provider,NGO,Volunteer,Admin}`. Shared UI belongs in `components`, route framing in `layouts`, reusable state in `hooks`, API calls and deterministic voice extraction in `services`. The provider dashboard uses real provider/donation responses. The voice client does not call a speech or LLM backend; it uses deterministic browser-side extraction, asks for missing values, and requires the provider to review and confirm the editable form before the API creates a record. Provider pickup coordinates are optional for donation registration but required for geographic matching.

Backend routes live in `app/api`, configuration in `app/core`, persistence in `app/database` and `app/models`, request/response types in `app/schemas`, and business operations in `app/services`. Route handlers delegate to services. The Rescue Relay engine is in `app/services/matching/engine.py`; allocation lifecycle and recipient administration have separate services.

## Provider prototype

`GET /api/v1/providers/demo` exposes a visibly labeled development provider. The Module 1 migration inserts this demo identity and representative donation records to populate the dashboard. If the provider record is missing, the demo endpoint creates it. This is a demonstration shortcut, not an identity or authentication mechanism; do not expose it as production authorization.

Donations have UUID identifiers, provider foreign keys, food and quantity fields, preparation and collection timestamps, pickup details, optional coordinates and notes, input method/language, lifecycle status, and audit timestamps. Available donations may be edited or cancelled. Cancelled donations are immutable. No donation is published until the provider submits the review form.

## Rescue Relay rules

Only meal-quantity donations with pickup coordinates can be automatically matched because recipient capacity is measured in meals and no weight-to-meal conversion is assumed. Candidates must be active, accepting, have coordinates, accept the exact food category, have remaining capacity, be inside their own maximum pickup distance, and be considered before the donation deadline.

Distance uses Haversine great-circle kilometres. Sorting is deterministic: distance ascending, avoid capacity above the current need, prefer more useful capacity, then recipient UUID. The engine creates positive offers up to the donation remainder and each recipient's remaining capacity.

Offers, accepted allocations, and pickup-in-progress allocations reserve recipient capacity. Delivered meals remain part of the donation's fulfilled quantity but no longer occupy current receiving capacity. Rejected, expired, and cancelled offers release capacity. Each donation and matching-cycle pair can contain only one offer per recipient. A row lock on the donation serializes its matching/respond operations; candidate recipient rows are locked in UUID order before reading capacity, and a database uniqueness constraint provides an additional duplicate guard. This protects concurrent allocation on PostgreSQL.

Acceptance changes only the allocation state. Donation state becomes `delivered` only once delivered allocations cover the whole donation; Module 2 does not expose pickup/delivery operations. Response timeouts trigger expiry and matching of unallocated meals against recipients not previously offered in that cycle. The worker is an asyncio task in the API process, configured by `ALLOCATION_ACCEPTANCE_TIMEOUT_MINUTES` and `ALLOCATION_EXPIRY_POLL_SECONDS`.

## Voice and fallback behavior

Speech recognition is feature-detected from `SpeechRecognition`/`webkitSpeechRecognition`; supported engines and languages vary. The UI handles permission, language, network, and no-speech errors and offers manual entry. Tamil (`ta-IN`), Indian English (`en-IN`), and Hindi (`hi-IN`) are selectable. Browser speech synthesis reads prompts when present. Extraction uses deterministic patterns for quantity, common units, food/category wording, explicit times, and explicit pickup wording. Ambiguous times and absent fields remain unanswered so the provider can clarify or edit them.

## Time handling

The provider portal presents date/time values in `Asia/Kolkata`. `datetime-local` input is sent without an offset, and Pydantic interprets naive values as India Standard Time before converting to UTC. Values containing explicit offsets are respected and normalized to UTC. PostgreSQL columns use `TIMESTAMP WITH TIME ZONE`; API responses return offset-aware UTC timestamps.

## Configuration and future modules

Copy `.env.example` to `.env`; never commit `.env` or real secrets. Compose starts PostgreSQL and persists data in a named volume. Add future schema changes as Alembic migrations and keep role-specific business logic in services.

Modules 0–2 do not include production authentication, an NGO frontend, volunteer assignment, or pickup tracking. Demo provider/recipient endpoints and the manual expiry endpoint are unauthenticated prototype tools. The in-process timeout worker is intended for one API process; multiple independent schedulers should be replaced by a shared task queue or scheduler before horizontal scaling.

## NGO portal (Module 3)

The NGO portal uses the existing recipient directory/profile and allocation APIs. Recipient allocation responses include the associated donation details; accept/reject actions remain server-owned. The interface refreshes recipient and allocation data every 30 seconds and immediately after an action, deriving reserved capacity from `offered`, `accepted`, and `pickup_in_progress` allocations. Its demo organisation selector is a convenience only: it is not authentication or authorization, and the API remains unauthenticated in this prototype. In-app offer/deadline/expiry/cancellation notices are session-local and based on refreshed API state; they are not push notifications.

## Volunteer pickup flow (Module 4)

Accepted allocations with a future deadline appear as pickup opportunities when the volunteer has a location within their configured radius. Claims lock volunteer and donation/allocation rows; the unique `pickups.allocation_id` constraint prevents duplicate assignments. Active tasks count against the volunteer assignment limit. `pickup_events` stores chronological status and verification history.

The flow is `assigned` → `at_pickup` → `food_collected` → `delivered`; cancellation and issue reports are explicit statuses. Arrival sets the allocation to `pickup_in_progress`. Only provider code verification records collection, and only recipient code verification marks the pickup and allocation delivered. Codes are HMAC-derived from `HANDOVER_CODE_SECRET` and a per-assignment nonce; only digests are stored. Provider and recipient endpoints reveal their own code only, and volunteer response schemas omit both codes.

Volunteer-to-provider distance uses Haversine direct distance for filtering. OpenStreetMap embeds and navigation links appear when coordinates exist; road distance and arrival times are not invented. Demo volunteer selection is not authentication; all routes need real authorization before public deployment.

## Admin operations and impact (Module 5)

Read-only admin endpoints aggregate in SQL and avoid joins that multiply split allocations. Donation list rollups use correlated subqueries; delivered food is summed once per delivered allocation. Date filters use inclusive UTC calendar dates. Trend series use donation registration time for donation activity and verified pickup delivery time for delivered meals. The network tables reuse providers, recipients, volunteers, allocations, pickups, and pickup events.

`allocations.accepted_at` records the actual acceptance time separately from `responded_at`, which may change during later lifecycle transitions. `donations.last_match_attempt_at` allows operations to distinguish a recorded matching attempt with no offers from a donation never submitted for matching. These fields were added in the admin analytics migration; old accepted timestamps are intentionally not inferred. Admin demo endpoints are unauthenticated and need role-based access controls before production.
