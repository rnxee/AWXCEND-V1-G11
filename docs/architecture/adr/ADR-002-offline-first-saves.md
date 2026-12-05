# ADR-002: Offline-first saves with idempotent request ids

- **Status:** Accepted (v1.1.0)
- **Date:** 2026-10-25
- **Deciders:** Team Batag

## Context

Players log sets between exercises, often in gyms with weak mobile data. A request can fail after the server has committed its transaction but before the client receives the response. Without an idempotency boundary, retrying that request could create a second workout or meal and award rewards twice.

## Decision

Signed-in players' workouts and meals are written to an account-scoped local store (`offline_store.py`) **before** any network request.
- Each queued operation gets a UUID `request_id`; the API payload sends the same value as `client_request_id`.
- Sync uploads serially with backoff: 5 seconds, doubling after each failure, capped at 3,600 seconds.
- A retry reuses the same request identifier, and the queue is retained after a failure.
- The server migration `20261025100000_offline_sync_idempotency.sql` adds `offline_sync_operations` with a unique `(user_id, request_id)` boundary. The wrapper returns the stored response for a repeated request instead of running the reward-producing function again.
- Rewards (XP, gold, streaks) are only shown after the server confirms them.

## Consequences

- **Good:** in tests, 0 records are lost and 0 duplicated (TC-13 to TC-15).
- **Good:** airplane mode no longer blocks logging.
- **Cost:** local data must never cross accounts. The store is keyed by user id, and a test covers this.
- **Cost:** until the migration and updated functions are deployed, queued records stay queued rather than being treated as synchronized. This is safe, but players see "pending sync".
