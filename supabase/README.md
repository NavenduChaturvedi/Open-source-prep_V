# Phase 3 Supabase cloud foundation

## Files

- `migrations/20261224000000_phase3_shared_learning_foundation.sql`
  - Creates `public.profiles`, `public.learning_connections`,
    `public.programmes`, `public.programme_visibility` and
    `public.activity_events`.
  - Enables RLS on every exposed table and grants only the minimum table
    privileges to `authenticated` (no privileges to `anon` or `public`).
  - Keeps `SECURITY DEFINER` RPC implementations in the unexposed `private`
    schema with `search_path = ''`; exposes only `SECURITY INVOKER` wrappers in
    `public`.
  - Validates event payloads and the strict summary allowlist in the database,
    derives ownership from `auth.uid()`, deduplicates by event ID and quiz
    `attempt_ref`, and blocks ingestion when sharing or the connection is
    inactive/revoked.
- `tests/phase3_security_test.sql`
  - Two-user RLS/RPC verification that runs inside one transaction and rolls
    back all test data.

## Local verification

The migration and tests were verified locally against a temporary PostgreSQL 18
cluster with a stubbed `auth.users`, `auth.uid()` (reading
`request.jwt.claim.sub`), and the `anon` / `authenticated` / `service_role`
roles. The test covers:

- own-row profile access, profile ownership reassignment denial, invalid
  timezone rejection;
- owner-only programme reads/writes and forged `owner_id` denial;
- pending requests, recipient-only acceptance/decline, requester self-accept
  denial, direct DML denial on connections/visibility/events;
- independent programme sharing in both directions, visibility/event/metadata
  hidden when unshared or when the connection is revoked;
- authentication required (no claim rejected), `anon` denied on all tables and
  RPCs, RPC wrappers `SECURITY INVOKER` with pinned `search_path`;
- allowlist rejection of notes, quiz answers and client-supplied `user_id`;
- idempotent duplicate event IDs and duplicate quiz attempt references;
- cross-user event ID collision as `conflict` without overwriting the original;
- revoked sharing/connection blocks new queued event ingestion.

Result: `Phase 3 security verification passed.`

## Remote application (pending admin credentials)

Applying to the dedicated Supabase project and running remote verification are
still pending because the workspace only has `SUPABASE_URL` and
`SUPABASE_ANON_KEY`. Admin access is required (`supabase login` /
`SUPABASE_ACCESS_TOKEN` for management operations and the database password or
direct Postgres connection for `supabase db push` / `psql`).

After admin credentials are supplied:

1. Confirm the target project and that the unrelated existing tables in
   `public` are left untouched.
2. Apply the migration non-destructively through the Supabase CLI or a
   transaction as the `postgres` role.
3. Create two test users through Supabase Auth admin tooling, verify with real
   JWTs/PostgREST that private data is isolated, connections require mutual
   consent, sharing is independent per direction/programme, revoked access and
   queued ingestion are blocked, duplicate submissions are idempotent and
   forged ownership is rejected. Run `tests/phase3_security_test.sql` as
   `postgres` (it rolls back).
4. Run the project's available Supabase database security advisors and resolve
   any findings introduced by these objects.
5. Remove or disable the test users before connecting real accounts.

Do not put a service-role key, JWT secret or database password in the desktop
app, `.env`, docs or git.
