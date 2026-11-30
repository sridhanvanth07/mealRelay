# MealRelay API Contract

## Conventions

- Base path: `/api/v1`
- JSON bodies use `snake_case` fields.
- UUIDs are used for provider and donation identifiers.
- Timestamps in responses are timezone-aware UTC. Offset-aware input is normalized to UTC. Naive `datetime-local` values are interpreted as India Standard Time (`Asia/Kolkata`).
- FastAPI validation errors use the standard `{"detail": [...]}` response. Business errors use `{"detail": "..."}`.
- Interactive schema: `/docs`; OpenAPI JSON: `/openapi.json`.

## Health

### `GET /api/v1/health`

Returns `200` with `{"status":"ok","database":"connected"}` when PostgreSQL is reachable. Returns `503` with a generic database-unavailable detail if the query fails.

## Providers

### `GET /api/v1/providers/demo`

Returns the development demo provider, creating it if absent. The response includes `id`, organization/contact information, pickup address, and `demo_identity: true`. The demo identity is a local prototype convenience and is not authentication.

### `GET /api/v1/providers/{provider_id}/donations`

Returns the provider's donations ordered newest first. Returns `404` if the provider does not exist.

## Donations

### `POST /api/v1/donations`

Creates a donation and returns `201`. Required fields:

```json
{
  "provider_id": "cd23e5e7-19f7-4c6a-8c8a-1826e4d01001",
  "food_name": "Rice and sambar",
  "food_category": "cooked_meal",
  "quantity": 40,
  "quantity_unit": "meals",
  "preparation_at": "2026-12-01T10:00:00",
  "pickup_address": "12 Anna Salai, Chennai",
  "collection_deadline": "2026-12-01T18:00:00",
  "input_method": "voice",
  "language_code": "en-IN"
}
```

Supported categories: `cooked_meal`, `rice_grains`, `curry`, `bakery`, `produce`, `other`. Supported quantity units: `meals`, `kg`, `litres`, `packs`, `boxes`, `items`. Quantity must be finite, greater than zero, and at most 100000. Collection deadline must be after preparation and in the future. `input_method` is `voice` or `manual`; voice requires `language_code` (`ta-IN`, `en-IN`, `hi-IN`), while manual input uses `null`. `latitude`, `longitude`, and `additional_notes` are optional. New donations have `available` status.

### `GET /api/v1/donations/{donation_id}`

Returns a donation or `404` if it does not exist.

### `PATCH /api/v1/donations/{donation_id}`

Edits one or more donation fields using a partial JSON object. The donation must be `available`; otherwise returns `409`. Required fields cannot be cleared. Quantity and time-window rules apply after merging the supplied values with the stored record.

### `POST /api/v1/donations/{donation_id}/cancel`

Cancels the remaining quantity on an `available`, `matched`, `partially_allocated`, or partially `accepted` donation. Open offers are cancelled and release recipient capacity; accepted/in-progress/delivered allocations are preserved. If there is no unallocated quantity left, returns `409`. Unknown donation returns `404`.

Every donation response includes its UUIDs, food details, quantity/unit, timestamps, pickup address, optional coordinates/notes, input method/language, status, and created/updated timestamps.

## Recipients

### `GET /api/v1/recipients`

Lists demo and configured recipients, including inactive records.

### `POST /api/v1/recipients`

Creates a recipient (`201`). Supply organization/contact details, address, optional coordinate pair, accepted category list, positive meal capacity, maximum pickup distance, availability (`accepting` or `unavailable`), and active status. Created through this endpoint, `demo_identity` is false. Duplicate email returns `409`.

### `GET /api/v1/recipients/{recipient_id}` and `PATCH /api/v1/recipients/{recipient_id}`

Retrieves or partially updates a recipient. A capacity decrease below currently reserved offer/accepted/in-progress meals returns `409`. Missing recipient returns `404`. Latitude and longitude must be supplied or changed together.

### `GET /api/v1/recipients/{recipient_id}/allocations`

Lists offer history for a recipient. Each allocation includes a `donation` object with food, quantity, pickup address/coordinates, preparation time, and collection deadline so the portal can render offers and history without duplicate donation lookups. Returns `404` for unknown recipients.

## Matching and allocations

### `POST /api/v1/donations/{donation_id}/match`

Locks the donation, calculates its unallocated meal quantity, ranks eligible recipients, and creates allocation offers. Only donations measured in `meals` with pickup coordinates and a future collection deadline can be matched (`422`/`409` otherwise). Repeating a call while offers are open returns the current matching cycle without duplicates. The response contains donation status, cycle number, quantity allocated, quantity still unallocated, and the cycle's offers.

### `GET /api/v1/donations/{donation_id}/allocations`

Returns all allocation records for a donation; unknown donation returns `404`.

### `POST /api/v1/allocations/{allocation_id}/accept` and `POST /api/v1/allocations/{allocation_id}/reject`

Respond to an open offer. Acceptance keeps the reserved meals against recipient capacity. Rejection releases its reservation and immediately tries other unoffered recipients in the same cycle. Rejection may include an optional `{"reason":"..."}` body (up to 500 characters), recorded in the allocation's `additional_notes`. Offers past their response deadline cannot be accepted; they are expired and fallback matching runs. Non-open offers return `409`.

### `POST /api/v1/allocations/process-expired`

Prototype/manual trigger for the same expiry and fallback pass used by the in-process scheduler. Returns counts of expired offers and replacement offers. This endpoint is unauthenticated in prototype mode and must be protected or removed in a production deployment.

## Donation/allocation statuses

Donation statuses: `available`, `matched`, `partially_allocated`, `accepted`, `pickup_in_progress`, `delivered`, `cancelled`. An accepted offer never marks a donation delivered. Allocation statuses: `offered`, `accepted`, `rejected`, `expired`, `pickup_in_progress`, `delivered`, `cancelled`. Offers reserve recipient capacity immediately; rejected, expired, and cancelled offers release it. Accepted, pickup-in-progress, and delivered allocations are preserved when remaining quantity is reoffered. A provider cancellation marks open offers cancelled and preserves accepted/completed portions.

## Prototype scope

The API and demo provider/recipient/volunteer endpoints are not authenticated. Portal selectors are for demonstration only. Handover codes are prototype checks, not food-safety certification. Pickup notices use polling. Route distances and arrival times are not fabricated when unavailable.

## Volunteers and pickup coordination

### `GET/POST /api/v1/volunteers`, `GET/PATCH /api/v1/volunteers/{volunteer_id}`

Lists demo volunteers, creates a prototype volunteer, retrieves a profile, or updates contact/location/availability/distance/assignment limit. Coordinates must be supplied as a pair. A maximum-assignment decrease below the active task count returns `409`.

### `GET /api/v1/volunteers/{volunteer_id}/tasks`

Lists the selected volunteer's tasks with donation, provider, and recipient details. Volunteer pickup responses never contain handover code fields.

### `GET /api/v1/pickups/available?volunteer_id={id}` and `POST /api/v1/pickups`

Returns accepted allocations without active assignments, filtered by the volunteer's available/active state, location, and maximum pickup radius. `distance_to_provider_km` is a Haversine direct-distance estimate. Road `journey_distance_km` is null when unavailable. Claim body: `{"allocation_id":"...","volunteer_id":"..."}`. The service locks volunteer/donation/allocation rows, checks the assignment limit and deadline, and uses a unique allocation constraint against duplicate claims. A cancelled pickup can be reassigned while retaining its event history.

### `GET /api/v1/pickups/{pickup_id}`, `PATCH /api/v1/pickups/{pickup_id}/status`, `POST /api/v1/pickups/{pickup_id}/cancel`, `POST /api/v1/pickups/{pickup_id}/report-issue`

Pickup statuses: `assigned`, `at_pickup`, `food_collected`, `delivered`, `cancelled`, `issue_reported`. Status updates allow arrival, issue report, or resuming an issue as assigned; notes are optional. Arrival changes allocation to `pickup_in_progress`. Volunteers cannot set collected or delivered directly. Cancelling before collection returns an in-progress allocation to `accepted` so another volunteer can claim it.

### `POST /api/v1/pickups/{pickup_id}/verify-pickup` and `/verify-delivery`

Body: `{"code":"123456"}`. Provider code is shown by `GET /api/v1/providers/{provider_id}/pickups` until pickup verification. Successful verification records collection and enables the separate recipient code, shown by `GET /api/v1/recipients/{recipient_id}/pickups` until delivery verification. Delivery verification updates pickup, allocation, and donation statuses. Codes are HMAC-derived using `HANDOVER_CODE_SECRET` and a per-assignment nonce; SHA-256 digests are stored. Volunteer schemas omit codes.

### `GET /api/v1/pickups/{pickup_id}/history`, `GET /api/v1/providers/{provider_id}/pickups`, `GET /api/v1/recipients/{recipient_id}/pickups`

Returns chronological events or stakeholder-specific pickup views. Provider views reveal only the provider code; recipient views reveal only the delivery code after collection. Demo routes remain unauthenticated and require access control before production use.

## Admin read-only analytics

All `/api/v1/admin` endpoints are unauthenticated in the prototype and must be protected with administrator authorization before deployment.

- `GET /admin/dashboard/summary`: current counts for registrations, delivered meals, active/expired/cancelled donations, pending offers, pickup states, providers, active recipients, and available volunteers.
- `GET /admin/analytics/impact?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`: period metrics and grouped chart series. Dates are inclusive UTC calendar days; `end_date` is inclusive.
- `GET /admin/analytics/donations`, `/allocations`, `/pickups`: chart aggregates for the same optional date range.
- `GET /admin/donations`: paginated (`limit` 1–200, `offset` >=0) and filterable by `category`, `provider_id`, `status`, `search`, `start_date`, and `end_date`. `expired` is derived from a past collection deadline for non-cancelled, non-delivered records.
- `GET /admin/donations/{donation_id}`: donation/provider, quantity rollups, allocations, pickup records, and pickup event history.
- `GET /admin/providers`, `/recipients`, `/volunteers`: network summaries with meals, capacity, assignments, and issue counts.
- `GET /admin/operations/issues`: bounded operational signals based on persisted match attempts, lifecycle states, deadlines, and pickup events.

### Metric definitions

- **Delivered meals** = sum of `allocations.allocated_quantity` where allocation status is `delivered`. Each allocation row is summed once, including split donations. Listed, offered, accepted, rejected, expired, and cancelled quantities are not rescued meals.
- **Completed donation** = donation status is `delivered`; completion rate divides these donations by donations registered in the selected date period.
- **Participating provider / recipient served** = distinct providers / recipients with at least one delivered allocation in the period.
- **Completed volunteer pickup** = pickup status is `delivered` and has a verified delivery timestamp.
- **Allocation acceptance rate** = accepted, pickup-in-progress, and delivered offer records divided by decided offers (those outcomes plus rejected and expired). Pending and cancelled offers are excluded. This is offer-count based, not quantity weighted.
- **Registration to first acceptance** averages `donations.created_at` to the earliest recorded `allocations.accepted_at`. Older records without `accepted_at` are excluded; the timestamp was added in Module 5 and is not backfilled with guessed values.
- **Assignment to delivery** averages `pickups.assigned_at` to verified `pickups.delivered_at` for completed pickups.
- **Delivered meals over time** is grouped by pickup delivery timestamp. The all-time total still counts delivered allocation rows lacking a pickup timestamp, but those legacy records cannot be placed on the time chart.

All quantities stay in their recorded units. No mass, currency, carbon, or savings conversion is reported.
