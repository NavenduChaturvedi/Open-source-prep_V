# Cloud-first migration record

## Multi-curriculum rollout (pending, on hold)

The [linked project preflight](ASSIGNMENT_REVIEW.md#phase-d-preflight)
found six recorded migrations. The migration list in the historical section
below describes earlier work and is not the live migration ledger.

The migration `20261231000000_learner_curriculum_assignments.sql` creates
the assignment table and listing RPC. It seeds no assignments. Content
ownership and historical activity do not determine enrolment.

- Assign Navendu **only End-term preparation** at launch.
- Confirm Vaishnavi's curriculum choices independently and assign only those.
  Leave unconfirmed choices unassigned.
- Defer Navendu's MAD-1 project preparation until **after January 10, 2027**.
- Defer Navendu's GSoC preparation until the next semester starts.

Each later assignment requires an explicit administrator decision. Never
create placeholders or use dates, scheduled jobs or defaults to grant access.
Verify the actual learner and programme UUIDs before each assignment. Preserve
all existing start dates, progress and quiz history, including on removal.

Before rollout, validate the full migration chain and learner isolation in
an isolated staging project. Confirm the assigned lists and curriculum reads
and writes with separate test accounts. Keep `ADMIN_USER_IDS` (comma-separated
auth user IDs), `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the server
environment. Leave the administrator list empty to disable assignment changes.

## Assignment API contract

Sign in first. `GET /api/programmes` lists only the caller's assignments.
Choose an entry explicitly, even if the list contains just one item.
Use its cloud UUID from `id` in `/api/programmes/<programme_id>/...` for
programme, week, day, activity, schedule, project, start-date and quiz requests.
The overview retains its display key in `id` and exposes the UUID separately
as `programme_id`. Use the quiz key returned by the quiz endpoint for attempts.
Individual attempt detail remains unsupported. Use the scoped attempt list.

| Condition | Flask response |
| --- | --- |
| Signed out | 401 `sign_in_required` |
| Missing or blank selection on a curriculum alias | 400 `programme_selection_required` |
| Unassigned or unknown cloud programme | 404 `programme_not_found` for an empty assignment lookup |
| Missing CSRF token on either visibility mutation | 403 `csrf_failed` |
| Missing or mismatched local account binding | 403 `account_mismatch` |
| Registered local programme without a cloud mapping | 409 `cloud_programme_not_ready` |

Authentication and required CSRF checks precede handler validation. Missing selection returns
`{"error":{"code":"programme_selection_required","message":"Select a curriculum to continue."}}`.
There is no fallback to a default or first programme. The selector remembers an explicit
choice across navigation and clears it at login, logout or discovery of a stale selection.
Account, sync controls, question banks and the shared dashboard are separate resources.
Assignment POST and DELETE require the target owner and programme UUIDs in JSON.
Only the acting administrator must be allowlisted. The target need not already be enrolled.

### Legacy sync routes

All three routes require the signed-in owner of the local database, a unique registered
local key to cloud UUID mapping and a current cloud assignment. An explicit local key
is accepted for compatibility. Neither a local key alone nor an administrator role
substitutes for an assignment. The background worker still uses its internal queue API.

| Route | Consumer and effect |
| --- | --- |
| PUT `/api/programmes/<programme_id>/visibility` | Legacy sync clients set local sharing intent and can wake the worker. |
| PUT `/api/shared/programmes/<programme_id>/visibility` | Connected learners set sharing for a connection. Local intent changes only after the server accepts it. |
| GET `/api/internal/outbox?programme_id=<id>` | Diagnostic clients read event counts by type and status for exactly one programme. Multiple IDs are rejected. |

No current browser code directly calls these three routes. Keep them for compatible
internal clients. Both PUTs require the session's `X-CSRF-Token` and a JSON boolean
`shared`. Shared visibility also requires `connection_id`. Do not infer a mapping
from titles or automatically assign a programme to bootstrap synchronization.

### Staging acceptance checklist

1. Use an isolated Supabase project and server with staging-only URL, anon key,
   service-role key, administrator allowlist and fresh local databases. Apply all
   nine repository migrations in order, including the assignment migration.
2. Use separate administrator, learner A and learner B identities, isolated browser
   profiles and separate bound app databases. Create synthetic curricula P and Q
   with overlapping activity and quiz keys. Start with no assignments. Assign A
   to P and Q, B to P. Confirm the assignment list, metadata and all scoped reads
   and writes with real JWTs. Verify empty, missing-ID and unassigned responses.
3. Check the effective table grants, RLS and RPC results for each role. Resolve the
   earlier shared-read policies against the intended assignment boundary before
   sign-off. Flask tests alone cannot establish database-wide restrictions.
4. Save different dates, completion states and quiz attempts. Reload and sign in
   again. Verify per-learner and per-programme history, answer confidentiality
   before submission, and repeat-submission behavior. Remove and restore an
   assignment through the admin API and verify preserved history.
5. Use a consenting staging connection and a mapped, assigned owner programme.
   Verify CSRF, local opt-in/out, remote refusal, queue counts and worker delivery.
   Confirm the mapping process for a new workspace and behavior for pending
   events after assignment removal. Resolve any legacy bootstrap dependency.
6. Exercise the dashboard, settings, activity and quiz pages in a browser,
   including selection changes across tabs and a removed assignment. Record
   staging results before any production decision.

## Historical cloud baseline (2026-12-27)

- The runnable product is a Flask application with Jinja/vanilla JavaScript,
  PostgreSQL/Supabase as its cloud source of truth, and no Next.js frontend.
  The `web/` Next.js app has been removed.
- Signed-in learners use their own Supabase account (email/password).  Access
  tokens stay in process memory only; refresh tokens live in the OS credential
  store.  The browser receives only an HttpOnly/SameSite=Strict Flask session
  cookie and a per-session CSRF token.  No service-role key is ever shipped to
  the browser.
- Before sign-in, only the sign-in page is served.  No curriculum, dashboard,
  progress, question-bank, or account UI is accessible anonymously.
- Each learner signs in with their own Supabase identity.  RLS and server-side
  RPCs return only that learner's data: personal start date, activity progress,
  quiz attempts, and question-bank attempts.  Shared content (curriculum owned
  by Vaishnavi, question banks owned by Navendu) is readable by all signed-in
  learners, but answer keys and explanations stay protected behind RPCs.
- The original Flask/Jinja/vanilla-JS frontend (`academy/templates` +
  `academy/static`) is the application frontend, served by `academy/web.py`.
- All `/api/*` endpoints route to Supabase via the signed-in user's JWT and
  PostgREST/RPC.  SQLite is not used by runtime routes.

## Applied Supabase migrations

- `20261227000000_cloud_first_learning_content.sql` — content tables, RLS,
  owner-only policies, revoked answer-table grants.
- `20261228000000_cloud_first_question_bank_rpcs.sql` — owner-checked question
  bank read/submit RPCs.
- `20261229000000_sanitize_question_bank_options.sql` — option sanitization.
- `20261230000000_cloud_first_shared_read_and_rpcs.sql` — shared read access for
  authenticated users, learner-owned `learner_programme_settings` (start date),
  relaxed cross-owner FKs on progress/attempt tables, shared question-bank
  list/detail/check RPCs, and curriculum quiz get/submit/list RPCs.
- `20261230000001_cloud_first_shared_programme_read.sql` — authenticated read
  policy on `programmes` so signed-in learners can discover the shared
  curriculum whose weeks, activities and quizzes are already shared-readable.

## Ownership

- End-term prep is owned by and assigned only to Navendu.
- Original curriculum (programme, weeks, activities, quizzes): Vaishnavi
  (`c2734f88-6b53-482a-8b51-6ecdef868dc9`).
- Question banks: Navendu
  (`2e96642d-e75c-4114-9fa0-b969c9b68983`).
- Learner progress, start dates, quiz attempts, question-bank attempts: owned by
  the signing-in learner (`auth.uid()`).

## Running the app

```powershell
cd C:\Users\Lenovo\Projects\GSoC-Academy
.\.venv\Scripts\python.exe app.py
```

Then open [http://127.0.0.1:5000/](http://127.0.0.1:5000/).  Unsigned users see
the sign-in page; signed-in learners see their private cloud workspace.

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Legacy SQLite-based tests exercise the previous local-first architecture and are
kept as invariants where compatible with the cloud-only runtime.
