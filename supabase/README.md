# Phase 3 Supabase cloud foundation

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
- `tests/phase3_security_test.sql`
  - Database-level two-user RLS/RPC verification that runs inside one
    transaction and rolls back all test data.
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

## Status

- Migration and SQL security test were verified locally against a temporary
  PostgreSQL 18 cluster and passed.
- `phase3_remote_verify.py` was verified locally against disposable PostgreSQL
  18 running the committed migration with a loopback Auth/PostgREST-compatible
  shim. Two consecutive runs passed all 38 checks; the first run cleared all
  test programmes/events/visibility rows and left no active connection, so the
  second run also passed from the same test users.
- **Nothing has been applied to the remote Supabase project yet.** The
  workspace only has `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
- The dedicated project currently reports `disable_signup = false`. This must
  be changed to disabled with admin access **before** any real user accounts
  are created. Do not run Phase 4 authentication integration until every remote
  step below passes.

## Required credentials

Keep operator credentials only in the operator shell/session or a password
manager. Never commit them, put them in the desktop app, or add a service-role
key/secret key/database password to `.env`.

Already present for the application/script:

- `SUPABASE_URL` (existing `.env`)
- `SUPABASE_ANON_KEY` (existing `.env`; publishable/legacy anon key only)

Needed now for remote setup (currently missing):

- `SUPABASE_ACCESS_TOKEN` or Supabase Dashboard login: a personal access token
  with access to the project (`auth_config_write` and `project_admin_write` for
  disabling signup; advisor read for the advisor endpoint), or use the
  Dashboard for the equivalent steps.
- Postgres connection as the `postgres` role for the target project: copy the
  full connection URI from Dashboard → **Connect** into `SUPABASE_DB_URL`
  (or provide the database password to the Supabase CLI).
  - Prefer **Session pooler** on port `5432` (IPv4) or **Direct connection** if
    your network/plan supports IPv6 or the IPv4 add-on.
  - Do not use the transaction pooler on port `6543` for migrations or
    `psql` migration sessions.
- Auth user provisioning access: Supabase Dashboard access, or an operator-only
  `SUPABASE_SERVICE_ROLE_KEY`/secret key for the Auth Admin API. A service-role
  key is required only for that admin action; it is never passed to
  `phase3_remote_verify.py` or stored in the repository/app.
- Temporary test-user values for the verification script:
  `PHASE3_TEST_USER_A_EMAIL`, `PHASE3_TEST_USER_A_PASSWORD`,
  `PHASE3_TEST_USER_B_EMAIL`, `PHASE3_TEST_USER_B_PASSWORD`.

## Local verification reference

The committed database test was run against a temporary PostgreSQL 18 cluster
with a stubbed `auth.users`, `auth.uid()`, and `anon` / `authenticated` /
`service_role` roles. It covers ownership isolation, forged ownership, mutual
consent, bidirectional independent sharing, unsharing, revocation, allowlist
rejection, duplicate event/attempt handling, cross-user event-ID conflict, and
privilege/structural checks. Result: `Phase 3 security verification passed.`

The remote script was exercised locally for 38 checks covering:

- dual test-user login with distinct Auth identities;
- profile own-row access, cross-user read/update denial, ownership reassignment
  denial, and invalid timezone rejection;
- owner-derived programme creation, forged `owner_id` denial on insert and
  update, pre-sharing read/update/delete isolation, and denied direct DML on
  connections/events/visibility;
- pending connection state, requester self-accept denial, pending sharing and
  ingestion block, recipient acceptance recording mutual consent;
- independent A→B and B→A programme sharing, unsharing hiding metadata,
  visibility and events while keeping owner history, and unshared/revoked
  ingestion blocking;
- duplicate event ID idempotency without overwriting original data, quiz
  `attempt_ref` deduplication, cross-user event ID `conflict`, rejection of
  notes/quiz answers/client-supplied `user_id`;
- connection revocation hiding shared data despite a stale `shared=true` flag,
  blocking queued ingestion, preventing further sharing/revocation actions, and
  allowing a fresh request/decline;
- `anon`/no-user-JWT denial on tables and RPCs.

The local harness was disposable and is not part of the repository.

## Exact remote setup and verification runbook

Run these steps from the repository root in PowerShell with the operator
credentials exported in the current shell. Replace `<project-ref>` with the
project reference from `SUPABASE_URL`; never echo tokens, passwords, or keys.

### 1. Preflight (no mutations)

Confirm the checkout is the accepted baseline (`cd895f9` or later containing
it) and record the existing remote tables. The planned tables must be absent
and unrelated existing tables must remain untouched:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 -c `
  "select n.nspname, c.relname
     from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where n.nspname in ('public','private') and c.relkind = 'r'
    order by 1,2;"
```

Also check that no unexpected pre-existing `private` schema/objects are
present. Stop and reconcile before applying if any planned Phase 3 table or
conflicting object already exists.

Check the current Auth setting without printing the full config:

```powershell
$authCfg = Invoke-RestMethod -Method Get `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/config/auth" `
  -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" }
$authCfg | Select-Object disable_signup, mailer_autoconfirm
```

### 2. Disable public signup before creating real accounts

This is mandatory before real accounts exist. It only updates
`disable_signup`; leave the other Auth settings unchanged.

```powershell
Invoke-RestMethod -Method Patch `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/config/auth" `
  -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" } `
  -ContentType "application/json" `
  -Body '{"disable_signup":true}' | Select-Object disable_signup
```

Require the result to be `True` (and re-read the setting if needed). Manual
provisioning below still works while public signup is disabled.

### 3. Manually provision two confirmed test users

Use two dedicated, non-real test identities (for example
`phase3-test-a@...` and `phase3-test-b@...`) with unique temporary passwords.

Preferred Dashboard path:

1. Authentication → Users → **Add user** → **Create new user**.
2. Enter the test email and password, and enable **Auto Confirm User** so
   password login works without a confirmation email.
3. Repeat for both test users.

Operator-shell Auth Admin API alternative (service-role key must never be
given to the desktop app or committed):

```powershell
$base = $env:SUPABASE_URL.TrimEnd('/')
$adminHeaders = @{
  apikey = $env:SUPABASE_SERVICE_ROLE_KEY
  Authorization = "Bearer $env:SUPABASE_SERVICE_ROLE_KEY"
}
$userABody = @{
  email = $env:PHASE3_TEST_USER_A_EMAIL
  password = $env:PHASE3_TEST_USER_A_PASSWORD
  email_confirm = $true
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/auth/v1/admin/users" `
  -Headers $adminHeaders -ContentType "application/json" -Body $userABody
```

Repeat the `POST /auth/v1/admin/users` call for test user B. The response
contains each Auth user `id`; the verification script discovers those IDs
through login.

### 4. Apply the migration non-destructively

Use a single transaction as the `postgres` role through the session pooler or
direct connection URI (not the transaction pooler):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 --single-transaction `
  -f supabase/migrations/20261224000000_phase3_shared_learning_foundation.sql
```

Reload the Data API schema cache if PostgREST still reports a missing table or
function:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -c "notify pgrst, 'reload schema';"
```

Verify that the five tables exist with RLS enabled:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -c `
  "select relname, relrowsecurity
     from pg_class
    where relnamespace = 'public'::regnamespace
      and relname in ('profiles','learning_connections','programmes',
                      'programme_visibility','activity_events')
    order by relname;"
```

CLI alternative: if you use Supabase CLI v3+ instead of `psql`, link the
project and apply only this same migration with
`npx supabase@latest db push --remote --dry-run` followed by
`npx supabase@latest db push --remote`. Do not apply it both ways.

The committed database test is optional on the remote database and can be run
as `postgres`; it executes inside one transaction and rolls back:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" $env:SUPABASE_DB_URL `
  -X -v ON_ERROR_STOP=1 -q -f supabase/tests/phase3_security_test.sql
```

It temporarily inserts fixed stub rows into `auth.users` and creates
`test_helpers`; skip it remotely if the managed `postgres` role does not allow
those operations. The remote Data API verification below is the primary remote
proof.

### 5. Run repeatable two-user remote verification

Export the temporary test-user credentials in the operator shell (do not commit
them; if not already in the shell, `SUPABASE_URL` and `SUPABASE_ANON_KEY` are
read from the repository `.env` by the script):

```powershell
$env:PHASE3_TEST_USER_A_EMAIL = "<test-user-a-email>"
$env:PHASE3_TEST_USER_A_PASSWORD = "<test-user-a-password>"
$env:PHASE3_TEST_USER_B_EMAIL = "<test-user-b-email>"
$env:PHASE3_TEST_USER_B_PASSWORD = "<test-user-b-password>"
```

Run with explicit confirmation:

```powershell
& .\.venv\Scripts\python.exe supabase/tests/phase3_remote_verify.py --confirm-remote-test
```

Expected ending:

```text
Phase 3 remote verification passed (38 checks).
```

Notes:

- The script only uses `SUPABASE_ANON_KEY` and the two user access tokens; it
  does not call Auth Admin or use admin credentials.
- It is repeatable: each run uses fresh UUIDs, revokes any stale active
  connection between the same two test users, deletes its test programmes on
  exit, and leaves no active connection.
- `--keep-test-data` is available only for debugging; do not use it for the
  final verification run.
- If any check fails, stop. Do not start Phase 4 until it passes.

### 6. Run Supabase database security advisors

Use Dashboard → **Advisors → Security** (Database Linter), or the Management
API endpoint (experimental; requires advisor read permission):

```powershell
Invoke-RestMethod -Headers @{ Authorization = "Bearer $env:SUPABASE_ACCESS_TOKEN" } `
  -Uri "https://api.supabase.com/v1/projects/<project-ref>/advisors/security"
```

Review every finding touching the Phase 3 tables (`profiles`,
`learning_connections`, `programmes`, `programme_visibility`,
`activity_events`), the Phase 3 private functions, or the public RPC wrappers.
Resolve any finding introduced by this migration, then rerun the security
advisors and the verification script. Record pre-existing unrelated advisor
findings without making unrelated or destructive changes.

### 7. Remove test users and temporary credentials

After verification and advisors pass, permanently delete both test Auth users
(hard delete, not soft delete) so their Phase 3 rows cascade away:

```powershell
$deleteBody = '{"should_soft_delete":false}'
Invoke-RestMethod -Method Delete `
  -Uri "$base/auth/v1/admin/users/<user-id-a>" `
  -Headers $adminHeaders -ContentType "application/json" -Body $deleteBody
Invoke-RestMethod -Method Delete `
  -Uri "$base/auth/v1/admin/users/<user-id-b>" `
  -Headers $adminHeaders -ContentType "application/json" -Body $deleteBody
```

Alternatively delete both users from Dashboard → Authentication → Users,
ensuring they are permanently deleted. Then:

- confirm `disable_signup` is still `true` before creating the real accounts;
- clear the temporary `PHASE3_TEST_USER_*` variables and any operator-only
  service-role/database-password/access-token values from the shell;
- leave existing unrelated remote tables and data untouched.

## Phase 4 gate

Do not begin Phase 4 authentication integration until all of the following are
true:

1. Migration applied to the dedicated remote Supabase project.
2. `phase3_remote_verify.py --confirm-remote-test` passes against that project
   with real JWTs/PostgREST and two manually provisioned test users.
3. Security advisors show no unresolved finding introduced by Phase 3.
4. Both test users are permanently removed and public signup is disabled.
