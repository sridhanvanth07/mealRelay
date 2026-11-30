# MealRelay database schema: Rescue Relay

Module 2 adds `recipients` and `allocations` and extends `donations`. Apply the schema with `alembic upgrade head`. The migration seeds four clearly marked fictional Chennai recipients and adds pickup coordinates to the seeded demo-provider donations.

## Relationships

```text
providers 1 ── * donations 1 ── * allocations * ── 1 recipients
```

### `recipients`

Each recipient has a UUID, organization/contact details, address, optional latitude/longitude pair, JSON accepted-food-category list, maximum receiving capacity in meals, maximum pickup distance in kilometres, `accepting`/`unavailable` status, active flag, demo flag, and created/updated timestamps. Missing coordinates are allowed for directory records but exclude that recipient from matching.

### `donations` additions

- `allocation_cycle` tracks manual retry cycles; fallback offers stay in the current cycle.
- `status` now uses `available`, `matched`, `partially_allocated`, `accepted`, `pickup_in_progress`, `delivered`, or `cancelled`.
- Existing optional pickup coordinates are now needed for matching. The provider form lets providers enter both together.

The engine matches only donations whose `quantity_unit` is `meals`. It never guesses conversions from kg, litres, or packs to meals.

### `allocations`

An allocation has UUID, donation and recipient foreign keys, positive allocated meal quantity, status, offered timestamp, response deadline, nullable response timestamp, optional notes, and matching-cycle number. A unique constraint on `(donation_id, recipient_id, cycle_number)` prevents a repeat offer to the same recipient within one cycle. Check constraints prevent non-positive quantities and invalid statuses. Indexes support per-donation history, per-recipient capacity/history, and expiry scans.

Statuses are `offered`, `accepted`, `rejected`, `expired`, `pickup_in_progress`, `delivered`, and `cancelled`. Offered, accepted, and pickup-in-progress quantities reserve recipient capacity. Delivered allocations no longer consume current receiving capacity but remain committed against the donation quantity. Rejected, expired, and cancelled allocations release both.

## Capacity and splitting example

For a 100-meal donation, suppose the ranked eligible recipients have 40, 60, and 25 meals of remaining capacity. The engine offers 40 to the first recipient and 60 to the second. It does not create a third offer because the donation is fully reserved. The current unallocated quantity is 0.

If the first 40-meal offer expires before response, that reservation is released. The second recipient's 60-meal offer stays reserved. The engine has 40 meals left to allocate and excludes both recipients already offered in this cycle. It can offer 25 to the third recipient and 15 to the next eligible recipient. The donation remains capped at 100 active/fulfilled meals.

Recipient remaining capacity is:

```text
max_receiving_capacity_meals
- sum(offered + accepted + pickup_in_progress allocation quantities)
```

Matching locks the donation row, then candidate recipient rows in UUID order, before checking/inserting offers. Acceptance/rejection and expiry lock the donation before its allocation rows. PostgreSQL transactions and the cycle uniqueness constraint guard concurrent calls. The SQLite test database validates service rules but does not emulate PostgreSQL row-level locking.

## Donation lifecycle consistency

- `available`: no active offers or accepted work remains.
- `matched`: the full donation is reserved by offers, but some offers are not yet accepted.
- `partially_allocated`: some quantity is reserved/accepted, with some donation quantity still available.
- `accepted`: accepted allocations cover the full quantity and no pickup is underway.
- `pickup_in_progress`: at least one allocation is being collected.
- `delivered`: delivered allocations cover the full donation quantity. No Module 2 API changes allocations to this state; pickup tracking is a later module.
- `cancelled`: the provider cancelled the remaining quantity. Open offers are cancelled; already accepted, in-progress, and delivered allocations are preserved.

## Demo recipients

The seed migration adds Annai Illam Community Kitchen, Thozhamai Food Collective, Little Plates Foundation, and Sunrise Neighbourhood Kitchen. They have different category lists, capacities, distances, and Chennai coordinates so matching can be demonstrated. These are fictional prototype records, not real organizations.

## Volunteer pickups (Module 4)

`volunteers` stores contact information, optional paired coordinates, maximum pickup distance, availability, active state, and simultaneous task limit. The migration seeds three fictional Chennai demo volunteers.

`pickups` links one allocation, donation, and volunteer. `allocation_id` is unique. A cancelled pickup can be reassigned and its event history retained. The record includes lifecycle timestamps, notes, provider/recipient verification digests, and a per-assignment nonce. `pickup_events` records status changes and failed verification attempts chronologically.

Codes are purpose-separated HMAC values derived from the pickup ID, random assignment nonce, and `HANDOVER_CODE_SECRET`; only SHA-256 digests are stored. Provider and recipient endpoints derive only their own currently valid code. Set a long random secret in the ignored `.env`. These are workflow checks for the prototype, not food-safety certification. Volunteer range matching uses Haversine distance; no road route distance or travel time is inferred.

## Admin analytics timestamps (Module 5)

`allocations.accepted_at` stores the first successful accept action and is not overwritten when an allocation later becomes delivered. It is nullable because earlier records may lack a trustworthy acceptance timestamp. `donations.last_match_attempt_at` records explicit matching attempts, including attempts that generate no offers. An index on `pickups.delivered_at` supports date-filtered delivery totals and trends. Delivered meals remain the sum of delivered allocation quantities; no conversion to kilograms, money, or environmental impact is stored or inferred.
