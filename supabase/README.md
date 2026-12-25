# Supabase cloud foundation (Phases 3–5)

## Files

- `migrations/20261224000000_phase3_shared_learning_foundation.sql`
  - Creates `public.profiles`, `public.learning_connections`,
    `public.programmes`, `public.programme_visibility` and
    `public.activity_events`.
  - Enables RLS on every exposed table and grants only the minimum table/column
    privileges to `authenticated` (no privileges to `anon` or `public`).
  - Keeps `SECURITY DEFINER` RPC implementations in the unexposed `private`
    schema with `search_path = ''`; exposes only `SECURITY INVOKER` wrappers in
    `public`.
  - Validates event payloads and the strict summary allowlist in the database,
    derives ownership from `auth.uid()`, deduplicates by event ID and quiz
    `attempt_ref`, and blocks ingestion when sharing or the connection is
    inactive/revoked.
  - This applied migration is frozen; Phase 4 is additive and leaves it
    unchanged.
- `migrations/20261225000000_phase4_devices.sql`
  - Adds `public.devices` with name/platform/client-version checks, a
    `user_id` default/cascade to `auth.users`, and forward-looking replacement
    columns.
  - Adds a single-primary partial unique index
    `devices_one_primary_idx` on `(user_id) where is_primary and revoked_at is null`.
  - Enables RLS with one own-row `SELECT` policy for `authenticated`; no direct
    `INSERT`/`UPDATE`/`DELETE` grants exist.
  - Adds `private.register_device` (`SECURITY DEFINER`, pinned empty
    `search_path`) to validate input, serialise per user, register/update the
    caller's device and make the first active device primary. Registers are
    idempotent per device ID; another user's device ID and revoked devices are
    refused. The public `register_device` wrapper is `SECURITY INVOKER` with
    pinned `search_path`, and execute is granted only to `authenticated`.
- `tests/phase3_security_test.sql`
  - Database-level two-user RLS/RPC verification for Phase 3 that runs inside
    one transaction and rolls back all test data.
- `tests/phase4_devices_test.sql`
  - Self-contained single-transaction PostgreSQL verification for two stub
    users covering anon/no-user denial, direct DML denial, ownership isolation,
    trimmed/boundary input, validation failures, idempotent re-registration,
    revoked-device refusal, replacement-primary selection, single-primary
    uniqueness, RLS/policy/index shape and explicit grants. Rolls back all data.
- `tests/phase3_remote_verify.py`
  - Repeatable remote verification for two manually provisioned Auth users
    through real password login and PostgREST/Data API calls.
  - Uses only the publishable/anon key and the two test-user passwords; never
    uses a service-role key, admin token, or direct database connection.
  - Refuses non-HTTPS remote URLs and obvious secret/service-role keys.
  - Requires `--confirm-remote-test` before making any network request.
  - Deletes the test programmes it creates (cascading its events and visibility
    rows) and revokes any active test-user connection on exit. Revoked
    connection rows remain until the test Auth users are removed because the
    Data API intentionally has no delete grant for connections.
- Application-side Phase 4 files and tests:
  - `academy/account.py`, `academy/auth_client.py`, `academy/secrets.py`
  - `tests/test_account.py` (mocked Auth/PostgREST plus fake credential store)
  - `tests/test_phase4_migration.py` (static migration security checks)
- Application-side Phase 5 files and tests (no new SQL migration):
  - `academy/sync/worker.py`, `academy/sync/client.py`,
    `academy/sync/__main__.py` — single-worker outbound sync, retry/backoff,
    auth retry, status and the `python -m academy.sync --once` helper
  - `academy/account.py` and `academy/auth_client.py` — bounded `Retry-After`
    parsing and coordinated sync API calls with one refresh/401 retry
  - `academy/api.py` and `academy/static/js/settings.js` — sync status and
    CSRF-protected manual Sync Now endpoints plus the Settings sync panel
  - `tests/test_sync.py` — fake Supabase HTTP transport and fake credential
    store coverage for retries, idempotency, permissions, isolation and UI

## Status

- **Phase 3 remote setup and verification are complete.** The committed Phase 3
  migration was applied unchanged to the dedicated Supabase project, public
  signup was set to disabled (`disable_signup = true`), the repeatable
  two-user remote verification passed all 38 checks through real Auth login and
  PostgREST, and both temporary test users were permanently deleted. All Phase 3
  tables are empty and `auth.users = 0`.
- **Phase 4 local database verification passed.** Against a temporary
  PostgreSQL 18 cluster with stub `auth.users`/`auth.uid()` and
  `anon`/`authenticated`/`service_role` roles, both committed migrations
  applied, `phase3_security_test.sql` reported `Phase 3 security verification
  passed.`, and `phase4_devices_test.sql` reported `Phase 4 devices verification
  passed.` (with verification rolled back). The temporary cluster and harness are
  not part of the repository and were removed.
- **Phase 4 migration and remote functional verification are complete.** The
  additive Phase 4 migration is applied to the dedicated project
  (`public.devices`, `private.register_device`, `public.register_device`, RLS
  and grants verified) and PostgREST's schema cache was reloaded. Two disposable
  confirmed Auth users were exercised through password login with the
  publishable key only; all checks passed and the users were then hard-deleted:
  - first device is trimmed and becomes primary; subsequent devices are
    non-primary; re-registering an owned device updates it without duplication;
  - own-row `SELECT` works, while the other test user sees none of it; a second
    user cannot register/overwrite another user's device ID;
  - direct `INSERT`/`UPDATE`/`DELETE` on `public.devices` and all anon table/RPC
    calls are denied;
  - blank/long name, blank/long platform, long client version and missing
    device ID return validation errors without changing existing rows;
  - a revoked device is refused, a new device becomes primary after the previous
    primary was revoked, and each user has at most one active primary.
- **Phase 5 outbound sync is implemented and app-side verified; no new
  migration was required or applied.** It uses the already-deployed Phase 3/4
  contract only: owner-scoped PostgREST rows in `public.programmes`,
  `set_programme_visibility`, `ingest_activity_events` and the existing
  authenticated reads/RPCs. The 17 Phase 5 tests cover offline→online
  recovery, duplicate delivery and stale-lease resend with the same event ID,
  transient/429/5xx retry with bounded exponential backoff and `Retry-After`,
  one-refresh 401 handling, revoked/incomplete-consent blocking, private
  programme exclusion, allowlisted quiz summary upload, concurrent local
  writes during HTTP, restart/logout queue preservation, two-user isolation,
  CSRF/status/manual endpoints, background worker startup and UI hygiene. The
  full pytest suite passed (`218 passed`) plus 11 Node Markdown tests.
- **Post-cleanup remote state is clean:** `auth.users = 0`, `public.devices = 0`,
  and all Phase 3 tables (`profiles`, `learning_connections`, `programmes`,
  `programme_visibility`, `activity_events`) are empty. `disable_signup` remains
  `true`. Security advisors were rechecked after Phase 4 and reported no Phase 4
  finding; unrelated Auth settings were left unchanged.
- **Runtime secret boundary:** the Flask app loads only the public
  `SUPABASE_URL` and `SUPABASE_ANON_KEY` (from `app.config`, `os.environ`, or
  the local untracked `.env`; `TESTING` ignores the repository `.env`). Operator
  credentials are never read by app config and must never enter the app,
  browser, SQLite, logs, docs, or Git.

## Runtime configuration and credential-manager behaviour

- `.env` is git-ignored. Application runtime requires only:
  - `SUPABASE_URL` — project URL, HTTPS (`https://<project-ref>.supabase.co`)
  - `SUPABASE_ANON_KEY` — publishable/legacy anon key only
- Operator-only values used solely by manual setup/verification commands (in
  the operator shell or local untracked `.env`, never in the app):
  - `SUPABASE_ACCESS_TOKEN` — Management API token for Auth settings, SQL
    queries and advisors
  - `SUPABASE_SERVICE_ROLE_KEY` — Auth Admin API only (creating/hard-deleting
    temporary test users)
  - `SUPABASE_DB_URL` — optional `postgres` session-pooler/direct connection
    for `psql` migrations and SQL tests; never the transaction pooler
- Phase 4 token handling:
  - Access tokens exist only in process memory while the app is running.
  - Refresh tokens are stored only in Windows Credential Manager through
    `keyring` (`academy/secrets.py`), using one fixed service namespace per
    Supabase URL.
  - If `keyring` or the Windows Credential Manager backend is unavailable or
    fails, sign-in/token persistence fails closed with an explicit message and
    no plaintext fallback. Local offline learning remains fully functional.
  - The local Flask session cookie is HttpOnly/SameSite=Strict; CSRF
    (`X-CSRF-Token`) is required for account/sync mutations. Account binding is
    stored in SQLite `sync_state` as a non-secret `cloud_user_id`; tokens never
    appear in API responses, logs, SQLite, browser storage, configuration, or
    repository files.
  - Windows prerequisite: verify `keyring.get_keyring()` can access Windows
    Credential Manager under the Windows account that runs the app. Automated
    tests fake the vault; if the runtime vault is unavailable, the app reports
    the error safely rather than falling back to plaintext.

## Local verification reference

Phase 3 database test coverage: ownership isolation, forged ownership, mutual
consent, bidirectional independent sharing, unsharing, revocation, allowlist
rejection, duplicate event/attempt handling, cross-user event-ID conflict, and
privilege/structural checks.

Phase 3 remote script coverage (38 checks): dual-user login; profile own-row
access, cross-user read/update denial, ownership reassignment denial and invalid
timezone rejection; owner-derived programme creation; forged `owner_id` denial
on insert/update; pre-sharing read/update/delete isolation; denied direct DML on
connections/events/visibility; pending connection state, requester self-accept
denial, pending sharing and ingestion block; recipient acceptance recording
mutual consent; independent A→B and B→A sharing/unsharing; unshared/revoked
ingestion blocking; event ID idempotency, quiz `attempt_ref` deduplication,
cross-user event-ID conflict, notes/quiz-answer/client-user_id rejection;
revocation hiding shared data despite stale flags and blocking queued ingestion;
and `anon`/no-user-JWT denial.

Phase 4 Python tests (`pytest`) cover auth client configuration validation,
fail-closed keyring storage, public-env loading ignoring operator secrets,
login/cookie profile/device registration and token hygiene, invalid
credentials/offline failures, CSRF enforcement without breaking local legacy
routes, first-login binding and wrong-account refusal, restart rehydration,
proactive refresh and single-flight concurrent refresh, vault failure blocking
new access tokens, 401 retry, logout vault clearing, and migration static
checks. The existing baseline suite, frontend tests, launcher tests and Node
Markdown tests remain passing.

Phase 5 sync tests (`tests/test_sync.py`) cover status/manual endpoints and
CSRF, default test-disabled config, offline retry/backoff, `Retry-After`
(429/5xx), duplicate and timeout-after-accept resend with the same event ID,
stale lease reclaim, one-refresh 401 handling and invalid-grant queue
preservation, revoked connection/partial consent/visibility rejection,
private programme exclusion and re-sharing, ingest status mapping and HTTP 400
isolation, allowlisted quiz summaries without private content, concurrent
local writes during HTTP, restart/logout rehydration, two-user isolation and
wrong-account refusal, background worker wake/sync and Settings UI/storage
hygiene. No test makes a real network call or touches the real Credential
Manager.

## Migration order and rules

1. Apply `20261224000000_phase3_shared_learning_foundation.sql` first.
2. Apply `20261225000000_phase4_devices.sql` second.
3. Reload the Data API schema cache after DDL:
   `notify pgrst, 'reload schema';`
4. Never edit an already-applied migration or drop/recreate Phase 3 objects;
   Phase 4 is additive only.
5. Apply as the `postgres` role through `psql` (session pooler/direct
   connection), the Management API SQL query endpoint, or Supabase CLI `db push`
   — do not mix methods for one migration.

## Exact remote setup and verification runbook (repeat for another project)

Run from the repository root in PowerShell with operator credentials exported
in the current shell. Replace `<project-ref>` with the project reference from
`SUPABASE_URL`. Never echo tokens, passwords, keys, or connection strings.
These steps were completed for the dedicated project; the sequence below is the
repeatable procedure for a fresh environment.

### 1. Preflight (no mutations)

Confirm the checkout is the accepted baseline and record existing remote tables;
planned tables should be absent and unrelated existing tables must remain
untouched:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 -c `
  "select n.nspname, c.relname
     from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where n.nspname in ('public','private') and c.relkind = 'r'
    order by 1,2;"
```

Check the current Auth setting without printing the full config:

```powershell
$authCfg = Invoke-RestMethod -Method Get `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/config/auth" `
  -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" }
$authCfg | Select-Object disable_signup, mailer_autoconfirm
```

### 2. Disable public signup before creating any accounts

This is mandatory; accounts are manually provisioned only. Only update
`disable_signup`; leave other Auth settings unchanged:

```powershell
Invoke-RestMethod -Method Patch `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/config/auth" `
  -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" } `
  -ContentType "application/json" `
  -Body '{"disable_signup":true}' | Select-Object disable_signup
```

Require `True` and re-read the setting if needed.

### 3. Manually provision two disposable confirmed test users

Use two dedicated, non-real test identities and unique temporary passwords.
Dashboard path: Authentication → Users → **Add user** → **Create new user**,
enable **Auto Confirm User**. Repeat for both users.

Operator-shell Auth Admin API alternative (service-role key must never be given
to the desktop app or committed):

```powershell
$base = $env:SUPABASE_URL.TrimEnd('/')
$adminHeaders = @{
  apikey = $env:SUPABASE_SERVICE_ROLE_KEY
  Authorization = "Bearer $env:SUPABASE_SERVICE_ROLE_KEY"
}
$userABody = @{
  email = "<test-user-a-email>"
  password = "<test-user-a-password>"
  email_confirm = $true
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/auth/v1/admin/users" `
  -Headers $adminHeaders -ContentType "application/json" -Body $userABody
```

Repeat for test user B.

### 4. Apply migrations in order (non-destructively)

Through `psql` (session pooler/direct connection, one transaction each):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 --single-transaction `
  -f supabase/migrations/20261224000000_phase3_shared_learning_foundation.sql

& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 --single-transaction `
  -f supabase/migrations/20261225000000_phase4_devices.sql
```

Alternative when only a Management API token is available: POST the migration
SQL as `{"query": "<sql>"}` to
`https://api.supabase.com/v1/projects/<project-ref>/database/query` with
`Authorization: Bearer $env:SUPABASE_ACCESS_TOKEN`. The Phase 3 and Phase 4
migrations were applied this way in the dedicated project (verify the endpoint
supports multi-statement DDL before relying on it). Do not apply migrations by
both methods.

Reload the Data API schema cache after DDL:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -c "notify pgrst, 'reload schema';"
```

Verify the five Phase 3 tables plus `public.devices` exist with RLS enabled,
and that both `register_device` functions have the expected security/grant
shape:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -c `
  "select n.nspname, c.relname, c.relrowsecurity
     from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public'
      and c.relname in ('profiles','learning_connections','programmes',
                        'programme_visibility','activity_events','devices')
    order by 1,2;"
```

Optional database SQL tests as `postgres` (each runs in one transaction and
rolls back):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 -q -f supabase/tests/phase3_security_test.sql
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 -q -f supabase/tests/phase4_devices_test.sql
```

Skip them remotely if the managed `postgres` role does not allow stub schema
inserts; the Data API verification below is the primary remote proof.

### 5. Run Phase 3 two-user remote verification

Export the temporary test-user credentials in the operator shell (do not commit
them; `SUPABASE_URL` and `SUPABASE_ANON_KEY` are read from the repository `.env`
by the script):

```powershell
$env:PHASE3_TEST_USER_A_EMAIL = "<test-user-a-email>"
$env:PHASE3_TEST_USER_A_PASSWORD = "<test-user-a-password>"
$env:PHASE3_TEST_USER_B_EMAIL = "<test-user-b-email>"
$env:PHASE3_TEST_USER_B_PASSWORD = "<test-user-b-password>"

& .\.venv\Scripts\python.exe supabase/tests/phase3_remote_verify.py --confirm-remote-test
```

Expected ending: `Phase 3 remote verification passed (38 checks).`

Notes: the script uses only `SUPABASE_ANON_KEY` and the two users' access
tokens; it never calls Auth Admin; it is repeatable (fresh UUIDs, revokes stale
connection, deletes its test programmes on exit). `--keep-test-data` is for
debugging only; do not use it for final verification.

### 6. Verify Phase 4 device registration/RLS remotely

Using only the publishable key, password-login each disposable confirmed user
through `/auth/v1/token?grant_type=password` and send Bearer access tokens to
PostgREST:

- Call `POST /rest/v1/rpc/register_device` with
  `{"p_device_id":"<uuid>","p_name":"...","p_platform":"windows"}` and an
  optional `p_client_version`; repeat for each user and verify first-device
  `is_primary=true`, later devices `is_primary=false`, and re-registering an
  owned device updates without creating extra rows or primaries.
- Call `GET /rest/v1/devices?select=...` as each user and confirm only own rows
  are returned.
- Confirm the other user cannot register/update the first user's device ID
  (403 `device_unavailable`), direct `POST`/`PATCH`/`DELETE` on
  `/rest/v1/devices` are denied, and `anon` calls to the table and RPC are
  denied.
- Confirm invalid input returns validation errors
  (`invalid_device_name`, `invalid_device_platform`, `invalid_client_version`,
  `invalid_device_id`) without changing stored rows.
- If revocation is exercised out-of-band as `postgres`, confirm a revoked device
  cannot be re-registered (`device_revoked`) and a new device becomes primary
  while the single active-primary rule continues to hold.
- Check the Data API schema cache if the RPC returns `PGRST202`; reload it as in
  step 4.

### 7. Run Supabase database security advisors

Use Dashboard → **Advisors → Security** or:

```powershell
Invoke-RestMethod -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" } `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/advisors/security"
```

Review every finding touching Phase 3 tables/RPCs or `public.devices` /
`register_device`, resolve any finding introduced by these migrations, then
rerun advisors and verification. Record pre-existing unrelated findings without
making unrelated or destructive changes.

### 8. Remove test users and temporary credentials

Hard-delete both test Auth users (not soft delete) so all their Phase 3 rows and
devices cascade away:

```powershell
$deleteBody = '{"should_soft_delete":false}'
Invoke-RestMethod -Method Delete `
  -Uri "$base/auth/v1/admin/users/<user-id-a>" `
  -Headers $adminHeaders -ContentType "application/json" -Body $deleteBody
Invoke-RestMethod -Method Delete `
  -Uri "$base/auth/v1/admin/users/<user-id-b>" `
  -Headers $adminHeaders -ContentType "application/json" -Body $deleteBody
```

Then verify and clean up:

- `auth.users` count is `0` (no test identities remain);
- `public.devices`, `profiles`, `learning_connections`, `programmes`,
  `programme_visibility` and `activity_events` contain no test rows;
- `disable_signup` is still `true` before any real accounts are created;
- clear temporary `PHASE3_TEST_USER_*` variables and operator-only
  service-role/database-password/access-token values from the shell;
- ensure no `supabase/.temp/`, tokens, or temporary verification scripts remain
  in the repository or workspace;
- leave unrelated remote tables/data untouched.

## Phase 5 outbound sync behaviour

- Runtime config: `SYNC_ENABLED` defaults to `true` outside `TESTING` and
  `false` under `TESTING`; `SYNC_BACKGROUND` defaults to enabled outside tests
  so normal runs use the daemon worker. Tests set `SYNC_ENABLED=True` and
  `SYNC_BACKGROUND=False` and call `run_once()` directly unless exercising the
  thread. Optional knobs: `SYNC_BATCH_SIZE`, `SYNC_LEASE_SECONDS`,
  `SYNC_BACKOFF_BASE_SECONDS`, `SYNC_BACKOFF_CAP_SECONDS`,
  `SYNC_BLOCKED_RETRY_SECONDS`, `SYNC_POLL_SECONDS`, `SYNC_JITTER`,
  `SYNC_CLOCK` and `SYNC_RANDOM`.
- Status mapping: `accepted`/`duplicate` → `synced`; `not_shared` or no
  active mutually consented connection → `blocked`; `invalid`/`conflict`/
  `not_owner` and per-event HTTP 400 rejection → `failed`; transient network,
  429/5xx and permission/auth errors stay `pending` with backoff and a safe
  `last_error` code. `Retry-After` (seconds or HTTP date, capped at 86400s) is
  honoured. A 401 triggers one coordinated refresh/retry.
- Privacy boundary: only events for programmes with local `shared = 1` are
  claimed; the worker aborts before upload if local sharing is turned off or
  the server does not confirm active consent/visibility. Event envelopes are
  built from the exact deployed allowlist (no `schema_version`, `device_id` or
  `device_seq`; no notes, lesson content, quiz answers or snapshots). Local
  rows are never deleted; they are marked `synced` only after acknowledgement.
- Endpoints/UI: `GET /api/sync/status` returns safe counts, state, last
  success/error and next attempt metadata (never tokens or URLs);
  `POST /api/sync/now` is CSRF-protected. Settings shows status, pending,
  blocked/failed counts and last successful sync with a manual Sync Now button.
- Manual check: `python -m academy.sync --once` runs one pass using the normal
  local runtime configuration. Never run it against real learner data for
  tests; automated coverage uses the static fake transport in `tests/test_sync.py`.

## Phase 4 credential-manager app check

1. Under the Windows account that runs the app, confirm
   `keyring.get_keyring()` resolves to a usable Windows Credential Manager
   backend. If not, the app must show an explicit unavailable-storage error and
   disable sign-in/token persistence; never add plaintext fallback.
2. Start the local app and confirm signed-out/offline local learning still
   works and `/api/health` responds.
3. Sign in from Settings with a manually provisioned confirmed account (public
   signup remains disabled). Confirm the browser receives only session/CSRF
   metadata — no access/refresh token or Supabase URL/key in HTML/JS/API
   responses/browser storage — and that refresh tokens are visible only in
   Windows Credential Manager.
4. Restart the app and confirm rehydration from the vault; sign out and confirm
   the vault entry is cleared.
5. Confirm first-login workspace binding stores only non-secret
   `cloud_user_id`/cached profile/device metadata in SQLite and a different
   cloud account is refused on the same local database.
