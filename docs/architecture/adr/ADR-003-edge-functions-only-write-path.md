# ADR-003: Edge Functions as the only write path, behind RLS and revoked grants

- **Status:** Accepted (2026-10-16)
- **Deciders:** Team Batag

## Context

The app must ship a Supabase **publishable** key so it can authenticate and call the backend. That key is not a server secret, so the database cannot treat possession of it as permission to change progress. A direct REST write to a table such as `workout_logs` would otherwise bypass the application's validation, sanctions and rate limits.

## Decision

1. Every write goes through an Edge Function. Each relevant function:
   - verifies the JWT in `_shared/auth.ts`;
   - checks sanctions and role permissions;
   - applies a per-user rate limit from `_shared/rateLimit.ts`;
   - validates and normalizes the request before calling the database.
2. Progress changes run as one Postgres transaction: the workout or meal row, XP/gold, rank, strength record, and the reversal on delete or edit are kept consistent.
3. Direct writes are revoked by `20261016140000_close_direct_writes.sql`; restricted tables have no public write grants, and new database functions end with `REVOKE EXECUTE … FROM PUBLIC, anon, authenticated`.
4. RLS remains enabled for reads, while service-role access is used only inside the trusted Edge Functions.

## Consequences

- **Good:** the client cannot award itself XP or bypass the server's ownership and moderation checks. A ban takes effect on the player's next request.
- **Good:** the old web app and the Flet client share the same rules.
- **Cost:** after a change to `_shared/`, every function must be redeployed, because each bundles its own copy.
- **Cost:** a cold start adds latency of about 1 s on the free plan.
