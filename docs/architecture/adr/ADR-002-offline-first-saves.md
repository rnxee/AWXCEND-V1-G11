# ADR-002: Offline-first saves with idempotent request ids

> **Rewrite: Renz Angelo S. Priela**

- **Status:** Accepted (v1.1.0)
- **Date:** 2026-10-25
- **Deciders:** Team Apollo

## Context

Players log sets between exercises, often in gyms with weak mobile data. Before v1.1.0, a failed request lost the workout or meal. Retrying a request whose response was lost could log it twice and award XP twice.

## Decision

Signed-in players' workouts and meals are written to an account-scoped local store (`offline_store.py`) **before** any network request.
- Each record gets a `request_id`.
- Sync uploads the queue with backoff: 5 s, doubling to at most 1280 s (the code also caps at 3600 s, but the exponent stops at 8).
- A retry reuses the same `request_id`.
- The server stores the id (migration `20261025100000_offline_sync_idempotency.sql`) and returns the first result for a repeated id instead of logging again.
- Rewards (XP, gold, streaks) are only shown after the server confirms them.

## Consequences

- **Good:** in tests, 0 records are lost and 0 duplicated (TC-13 to TC-15).
- **Good:** airplane mode no longer blocks logging.
- **Cost:** local data must never cross accounts. The store is keyed by user id, and a test covers this.
- **Cost:** until the migration is deployed, queued records stay queued. This is safe, but players see "pending sync".
