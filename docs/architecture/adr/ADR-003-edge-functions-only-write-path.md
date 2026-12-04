# ADR-003: Edge Functions as the only write path, behind RLS and revoked grants

> **Rewrite: Renz Angelo S. Priela**

- **Status:** Accepted (2026-10-16)
- **Deciders:** Team Apollo

## Context

The app ships the Supabase **publishable** key. Supabase grants new tables and functions to `anon` and `authenticated` by default. That means anyone holding the app could call the database API directly and write any XP value.

## Decision

1. Every write goes through an Edge Function. Each function:
   - checks the JWT;
   - checks sanctions (`_shared/auth.ts`);
   - checks role permissions (`_shared/permissions.ts`);
   - applies a per-user rate limit (`_shared/rateLimit.ts`);
   - validates the input.
2. Progress changes run as one Postgres transaction: XP, rank, strength record, and the reversal on delete or edit.
3. Direct writes are revoked (`20261016140000_close_direct_writes.sql`). Every new database function ends with `REVOKE EXECUTE … FROM PUBLIC, anon, authenticated`.
4. RLS stays on for reads.

## Consequences

- **Good:** the client cannot award itself XP. A ban takes effect on the player's next request.
- **Good:** the old web app and the Flet client share the same rules.
- **Cost:** after a change to `_shared/`, every function must be redeployed, because each bundles its own copy.
- **Cost:** a cold start adds latency of about 1 s on the free plan.
