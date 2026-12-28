# Cloud-first migration record

## Current state — Cloud applied (2026-12-27)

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

- Curriculum (programme, weeks, activities, quizzes): Vaishnavi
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
