# Shared Learning Platform Architecture Proposal

**Status:** Phases 3–5 implemented and verified; Phases 6–8 proposed and not implemented
**Date:** 2026-12-25 (proposal baseline 2026-12-24)
**Baseline:** existing GSoC Academy at commit `84ed75a`
**Scope:** two-person local-first shared learning platform using Supabase Auth, PostgreSQL/RLS and outbound HTTPS sync.

> Implementation status: the proposal below remains the approved target architecture. Shared-platform Phase 3 (Supabase schema, RLS, RPCs and remote two-user verification), Phase 4 (local account authentication, keyring refresh-token storage, CSRF-protected session endpoints, first-login workspace binding and initial primary device registration) and Phase 5 (outbound asynchronous sync worker for locally shared programmes, retries/backoff/`Retry-After`, single-refresh 401 handling, sync status and manual Sync Now) are complete. Phase 5 is app-side only and uses the existing deployed Phase 3/4 migration/RPC contract; no new migration was added. Partner sharing/connection UI, backfill, device replacement, shared dashboard and hardening (Phases 6–8) are not implemented yet. See `supabase/README.md` for applied migrations, verification evidence and operator runbook.

---

## 0. Architecture decisions (approved)

### Product and UI
- Two equal learners, no teacher/student/grading/approval workflow.
- Each learner has independent accounts, programmes, schedules, progress and quiz history.
- The existing Flask + SQLite + Jinja + vanilla JS application, its pages, visual language, curriculum files, quiz behaviour and Windows launcher are preserved.
- Multi-programme support is added locally; the existing GSoC content stays unchanged and is registered as the built-in `gsoc-academy` programme.
- New programmes use local content packs; no cloud content migration or Supabase Storage.

### Privacy, sharing and connections
- **Programmes are private by default.**
- The two accounts are linked by an explicit server-side connection (`learning_connections`) with **mutual consent**; either learner can revoke it. No sharing is implied merely by being signed in.
- Per-programme visibility (`programme_visibility`) is explicitly enabled per connection; all sharing permissions are validated server-side by RLS/RPCs, never only by frontend controls.
- Only events from programmes visible to an active connected learner are uploaded/included in shared calculations.
- Private programmes are **completely excluded** from shared metrics and timeline.
- Lesson content, curriculum detail, notes and full quiz history/answers/snapshots stay local and private.
- Programme content sharing is out of scope; no content-sharing table is introduced.
- Timezone is stored on `profiles` as an IANA name defaulting to `Asia/Kolkata`; all event timestamps remain UTC, while daily/weekly/streak buckets convert using the learner's profile timezone.

### Content authoring
- Markdown + JSON remain the source of truth. The programme loader is generalised for multiple independent programmes while preserving the existing GSoC content structure and strict legacy validation.
- The engineering question bank is a **separate collection** with its own importer and question schema — not forced into daily programme/week/activity/quiz structures.

### Shared dashboard
Metrics use **estimated learning minutes** (planned activity minutes), not actual time spent. No keystrokes, screenshots, page-open tracking, time-on-page, surveillance or leaderboard/ranking.

- Activities completed.
- Estimated learning minutes completed.
- Quizzes attempted and results (score/max score, passed).
- Project milestones completed.
- Daily goal completion (per learner, default 90 estimated minutes; met when completed activities reach the target).
- Weekly active learning days (at least one meaningful completed activity on that local day) and weekly consistency (`active_days / 7`).
- Programme progress for shared programmes.
- Recent activity timeline.
- Optional learning streak (consecutive active days).

Implementation definitions (proposed defaults):
- A learner's "day" and "week" use `profiles.timezone`; week is Monday–Sunday.
- Weekly consistency is `active_days / 7` for the current calendar week (so mid-week it is naturally out of 7).
- Shared daily-goal progress is computed from completions in **shared programmes only**, so private programme minutes never leak into the shared dashboard. The learner's personal view can still use all programmes.
- Streak counts consecutive active days ending today if today is active, otherwise ending yesterday.
- Quiz attempts complete the quiz activity once (keeping the first completion timestamp), but every attempt is counted as a quiz attempt with its result. Estimated minutes are counted once per completed activity.

### Authentication and security
- Supabase accounts are manually provisioned in the dedicated project already created; public signup disabled.
- Email/password login from local Flask; no password or tokens stored in browser.
- Local token storage uses **Python `keyring` targeting Windows Credential Manager** (approved); HTTP calls use **`httpx`** over HTTPS with certificate verification. If secure credential storage is unavailable, fail safely with a clear explanation — never fall back to plaintext token storage.
- Never include `service_role` or other privileged keys in the app, setup files, browser or logs.
- RLS and security-definer RPCs enforce all data boundaries, connection consent, programme visibility and ownership.

### Devices and sync
- One **primary device** per learner initially; schema remains extensible for multiple devices.
- Device replacement requires explicit confirmation, revokes the previous device and registers the replacement. Pending old-device outbox events must be synced/reconciled before retirement or explicitly acknowledged; local pending events are never silently discarded.
- Local SQLite is the source of truth for local learning.
- Meaningful events are written atomically with local state into a local outbox for programmes shared over an active connection.
- Sync runs asynchronously when online with retries, exponential backoff and idempotent server ingestion.
- Polling drives the shared dashboard initially; Realtime is deferred.
- Optional one-time historical backfill of completions and quiz summaries after explicit consent.
- New activity events sync automatically only for explicitly shared programmes.
- Before migrating the existing installation's database, take a verified backup, test the migration on a copy, verify preservation and integrity, then migrate the actual database. Never merge another learner's database into it.

### Implementation constraints
- Keep Flask, SQLite, Jinja and vanilla JS. No React, Docker, microservices, ORM or frontend build chain.
- Preserve existing routes, API response compatibility, curriculum packs and quiz protections.
- Lossless SQLite migration with verified backup, copy test and tests; app remains fully usable offline.
- Avoid event-sourcing complexity: events are a transport/idempotency and summary log, not the local source of truth.
- Use the dedicated Supabase project; create test users and verify two-user isolation, consent, privacy, unauthorized writes and dashboard access before connecting either real account.

---

## 1. Existing application summary and reuse

- `academy/__init__.py`: Flask factory; registers `api` (`/api`) and `web` page-shell blueprints; content cached per process; one programme only.
- `academy/db.py` + `schema.sql`: SQLite schema v1 (`settings`, `activity_progress`, `quiz_attempts`, reserved `activity_notes`); `PRAGMA user_version`; no migration runner yet.
- `academy/content.py`: file-based 12-week × 7-day × 90-minute validator/models; strict constants must stay valid for unchanged GSoC content while a general loader supports other programme shapes.
- `academy/learning.py`: schedule from one `settings.start_date`; completion is `INSERT OR IGNORE` (keeps first timestamp); undo deletes row; catch-up and project progress derived from content + completion map.
- `academy/quiz.py`: server-side scoring, allowlisted quiz payload, immutable attempts with snapshot/answers/result/content/scoring version, idempotency key support, quiz completion inside `BEGIN IMMEDIATE`.
- `academy/api.py`: current `/api/programme`, weeks/days/activities, settings/start-date, today/catch-up, complete/undo, quizzes/attempts, projects; JSON error shape.
- Frontend: no build; `app.js` fetch/error helpers + page scripts rendering HTML from local API. `base.html` sidebar/topbar; `app.css` design system.
- `launcher.py`: Tkinter manages child `app.py` on `127.0.0.1:5000`, probes `/api/health` and `/api/settings/start-date`, writes `data/launcher-server.log`, stops only its own child. Launcher can remain essentially unchanged.
- Tests: 10 Python modules + JS markdown test; isolated temp content/DB.

**Reuse unchanged:** curriculum files, quiz scoring/privacy logic, CSS/design components, existing routes/response shapes, launcher start/stop/probe, local offline behaviour.
**Extend:** SQLite migration/schema, content loader/registry, programme-scoped state/API, outbox emission inside existing transactions, settings/UI additions, new shared page.

---

## 2. Final proposed Supabase schema

All tables in `public`, UUID keys, `timestamptz`, RLS enabled, default deny. No content-sharing table, no notes/lesson content/quiz snapshots/answers, no analytics or tracking columns. Event timestamps stay UTC (`timestamptz`); profile timezone is used only for day/week/streak calculations.

```sql
-- Profiles: one row per manually provisioned auth user.
create table profiles (
    user_id uuid primary key references auth.users(id) on delete cascade,
    display_name text not null check (char_length(display_name) between 1 and 60),
    timezone text not null default 'Asia/Kolkata',       -- IANA name, validated via pg_timezone_names in RPC/trigger
    daily_goal_minutes integer not null default 90 check (daily_goal_minutes between 1 and 1440),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Explicit two-person connection with mutual consent; either member can revoke.
create table learning_connections (
    id uuid primary key default gen_random_uuid(),
    user_a uuid not null references auth.users(id) on delete cascade,
    user_b uuid not null references auth.users(id) on delete cascade,
    requested_by uuid not null references auth.users(id) on delete cascade,
    user_a_consented_at timestamptz,
    user_b_consented_at timestamptz,
    created_at timestamptz not null default now(),
    revoked_at timestamptz,
    revoked_by uuid references auth.users(id),
    check (user_a < user_b),                             -- canonical ordering prevents duplicate pairs
    check (requested_by in (user_a, user_b))
);
create unique index learning_connections_active_pair_idx
    on learning_connections(user_a, user_b) where revoked_at is null;
create index learning_connections_user_a_idx on learning_connections(user_a);
create index learning_connections_user_b_idx on learning_connections(user_b);

-- Devices: one active primary device per user; replacement fields preserve explicit handover.
create table devices (
    id uuid primary key,                               -- client-generated UUIDv7
    user_id uuid not null references auth.users(id) on delete cascade,
    name text not null check (char_length(name) between 1 and 80),
    platform text not null default 'windows',
    client_version text,
    is_primary boolean not null default false,
    created_at timestamptz not null default now(),
    last_seen_at timestamptz,
    revoked_at timestamptz,
    replaced_by uuid references devices(id),
    replaces_device_id uuid references devices(id),      -- pending replacement link while old remains primary
    replacement_requested_at timestamptz,              -- old device notified to drain outbox
    outbox_drained_at timestamptz,                     -- old device confirmed pending queue empty
    replacement_confirmed_at timestamptz               -- explicit replacement/unsynced acknowledgement
);
create index devices_user_idx on devices(user_id);
create unique index devices_one_primary_idx
    on devices(user_id) where is_primary and revoked_at is null;

-- Programmes: minimal metadata only; lesson content stays local.
create table programmes (
    id uuid primary key,                               -- client-generated UUIDv7
    owner_id uuid not null references auth.users(id) on delete cascade,
    client_key text not null,                          -- stable local key, e.g. 'gsoc-academy'
    title text not null check (char_length(title) between 1 and 120),
    total_days integer check (total_days is null or total_days > 0),
    total_activities integer not null default 0 check (total_activities >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (owner_id, client_key)
);

-- Per-programme visibility preference for a connection. Row absent or shared=false means private.
create table programme_visibility (
    programme_id uuid not null references programmes(id) on delete cascade,
    connection_id uuid not null references learning_connections(id) on delete cascade,
    shared boolean not null default false,
    updated_by uuid not null default auth.uid() references auth.users(id),
    updated_at timestamptz not null default now(),
    primary key (programme_id, connection_id)
);
create index programme_visibility_connection_idx on programme_visibility(connection_id) where shared;

-- Append-only meaningful event log (transport/idempotency/timeline only).
create table activity_events (
    id uuid primary key,                               -- client event UUIDv7, immutable across retries
    user_id uuid not null references auth.users(id) on delete cascade,
    device_id uuid not null references devices(id) on delete restrict,
    device_seq bigint not null check (device_seq > 0), -- monotonic local sequence
    programme_id uuid not null references programmes(id) on delete cascade,
    event_type text not null check (event_type in (
        'activity_completed', 'activity_undone', 'quiz_attempt_recorded'
    )),
    activity_ref text not null,                        -- activity ID within programme
    activity_type text not null,                       -- lesson/exercise/review/project_milestone/quiz...
    revision integer not null check (revision >= 1),   -- per (programme, activity) local state revision
    estimated_minutes integer not null default 0 check (estimated_minutes >= 0),
    occurred_at timestamptz not null,                  -- actual completion/submission time (client)
    recorded_at timestamptz not null default now(),    -- server receipt time
    schema_version smallint not null default 1,
    summary jsonb not null default '{}'::jsonb,        -- strict allowlisted keys only
    unique (device_id, device_seq),
    unique (user_id, id)
);
create index activity_events_user_time_idx on activity_events(user_id, occurred_at desc);
create index activity_events_programme_time_idx on activity_events(programme_id, occurred_at desc);

-- Current completion projection per learner/programme/activity.
create table activity_progress (
    user_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null references programmes(id) on delete cascade,
    activity_ref text not null,
    completed boolean not null,
    completed_at timestamptz,
    activity_type text not null,
    estimated_minutes integer not null default 0 check (estimated_minutes >= 0),
    revision integer not null check (revision >= 1),
    last_event_id uuid not null references activity_events(id),
    updated_at timestamptz not null default now(),
    primary key (user_id, programme_id, activity_ref),
    check ((completed and completed_at is not null) or (not completed and completed_at is null))
);
create index activity_progress_programme_idx on activity_progress(programme_id, completed);

-- Quiz attempt summaries only: never answers, snapshots, answer keys or explanations.
create table quiz_attempts (
    id uuid primary key,                               -- stable local attempt_ref
    user_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null references programmes(id) on delete cascade,
    quiz_ref text not null,
    activity_ref text not null,
    content_version text not null,
    scoring_version integer not null check (scoring_version >= 1),
    score integer not null check (score >= 0),
    max_score integer not null check (max_score > 0),
    passed boolean not null,
    submitted_at timestamptz not null,
    recorded_at timestamptz not null default now(),
    check (score <= max_score)
);
create index quiz_attempts_user_time_idx on quiz_attempts(user_id, submitted_at desc);
create index quiz_attempts_programme_idx on quiz_attempts(programme_id, submitted_at desc);
```

Allowlisted `summary` keys (validated in ingest RPC; reject unknown keys/types/text limits):

- all events: `title` (activity title snapshot, max 200 chars), optional `week`, `day`, optional `project_id`/`milestone_id`.
- `quiz_attempt_recorded`: `quiz_id`, `attempt_id`, `score`, `max_score`, `passed`, `percentage` (derived/validated server-side), `content_version`, `scoring_version`.
- No free-form notes, prompts, answers, explanations, lesson text or URLs.

Write/read contracts:

- `request_connection(p_partner_user_id uuid)`, `respond_connection(p_connection_id uuid, p_accept boolean)`, `revoke_connection(p_connection_id uuid)` — security definer. Request inserts canonical `(user_a < user_b)` with requester consent timestamp and other consent null; only the other member can accept/decline; decline marks the pending row revoked; mutual active consent requires both timestamps present and `revoked_at is null`. Either member can revoke. No client can set consent for the other user.
- `set_programme_visibility(p_programme_id uuid, p_connection_id uuid, p_shared boolean)` — security definer. Requires caller owns the programme and the connection is active and includes caller; upserts `programme_visibility` with `updated_by = auth.uid()`. Client cannot write permissions directly.
- `ingest_activity_events(p_events jsonb)` — security definer; caller JWT only; validates primary non-revoked device, programme ownership, schema/allowlist, an active mutual connection and `programme_visibility.shared = true` for that programme/connection. If visibility is absent/private or consent is missing, rejects the event without applying it (local queue keeps it pending/marks it blocked). Inserts events idempotently (`on conflict do nothing`); updates projections by revision rule, including marking a quiz activity complete from its first `quiz_attempt_recorded` event while counting estimated minutes once; inserts quiz summaries idempotently; returns per-event `accepted | duplicate | superseded | conflict | not_shared`.
- `upsert_programme(...)`, `register_device(...)`, `begin_device_replacement(p_old_device_id uuid, p_new_device_id uuid, ...)`, `mark_old_device_outbox_drained(p_device_id uuid)`, `complete_device_replacement(p_new_device_id uuid, p_confirm_unsynced boolean default false)` — metadata/device-only RPCs with ownership, explicit confirmation and single-primary rules (details in section 4.3).
- `get_shared_overview(p_from date, p_to date)`, `get_shared_timeline(p_before timestamptz, p_limit int)` — security definer, read-only. Caller must be a member of an active mutual connection; returns only the connected partner/self and programmes where that connection has `programme_visibility.shared = true`; private programmes excluded before aggregation. Caller cannot query arbitrary accounts.

---

## 3. Local SQLite migration plan

### 3.1 Target local schema (single migration v1 → v2)

Keep existing `db.py` connection pattern and add a versioned migration runner. Proposed **one migration to version 2** in Phase 1 so later phases do not keep changing schema:

- **`programmes`** (local): `id TEXT PK` (stable local key, e.g. `gsoc-academy`), `title`, `description`, `content_dir`, `content_kind`, `total_days`, `days_per_week`, `daily_minutes`, `total_activities`, `cloud_programme_id TEXT UNIQUE NULL`, `shared INTEGER NOT NULL DEFAULT 0 CHECK (shared IN (0,1))`, `created_at`, `updated_at`. `shared` is local intent for the active connection only; the server-side `programme_visibility` row is authoritative.
- **`programme_settings`**: `(programme_id, key)` PK, `value TEXT`, FK to `programmes(id) ON DELETE CASCADE`. Holds per-programme `start_date`, daily goal overrides if any, selection metadata. Existing `settings.start_date` is copied to `('gsoc-academy', 'start_date')`; legacy `settings` row remains for compatibility.
- **`activity_progress`** rebuilt to:
  ```sql
  (programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
   activity_id TEXT NOT NULL,
   completed INTEGER NOT NULL CHECK (completed IN (0,1)),
   completed_at TEXT,
   revision INTEGER NOT NULL CHECK (revision >= 1),
   updated_at TEXT NOT NULL,
   PRIMARY KEY (programme_id, activity_id))
  ```
  Legacy rows migrate to `programme_id='gsoc-academy'`, `completed=1`, `revision=1`, `updated_at=completed_at`. Existing queries read only `completed=1` so current API meaning is unchanged. Undo now sets `completed=0`, clears `completed_at`, increments `revision` (instead of deleting), preserving revision for sync without exposing tombstones to existing progress views.
- **`quiz_attempts`**: keep integer `id` and all existing columns/immutability; add `programme_id TEXT NOT NULL` (backfilled `gsoc-academy`) and `attempt_ref TEXT NOT NULL UNIQUE` (UUID generated during migration for existing rows, UUIDv7 for new rows). Unique index on `attempt_ref`. Existing API still returns integer `id`; sync uses `attempt_ref`.
- **`outbox_events`**:
  ```sql
  seq INTEGER PRIMARY KEY AUTOINCREMENT,          -- local monotonic device sequence
  id TEXT NOT NULL UNIQUE,                        -- UUIDv7 event ID, immutable on retry
  programme_id TEXT NOT NULL,
  event_type TEXT NOT NULL,                       -- activity_completed/activity_undone/quiz_attempt_recorded
  activity_ref TEXT NOT NULL,
  activity_type TEXT NOT NULL,
  revision INTEGER NOT NULL,
  estimated_minutes INTEGER NOT NULL DEFAULT 0,
  occurred_at TEXT NOT NULL,
  summary_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',         -- pending/sending/blocked/acked/quarantined/conflict
  attempt_count INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TEXT,
  last_error TEXT,
  created_at TEXT NOT NULL,
  acked_at TEXT
  ```
  Partial index on `(status, next_attempt_at, seq)` for pending work. Acked rows may be pruned after a retention window; pending/blocked rows are never silently dropped.
- **`sync_state`**: key/value (`cloud_user_id`, `device_id`, active `connection_id`, last known connection/visibility state, pending replacement request, `last_sync_at`, `last_dashboard_cache_json`, `last_dashboard_cache_at`, etc.). Never stores tokens.
- **`activity_notes`** stays unchanged and local-only.
- **Engineering question bank (separate from programmes):** `question_banks(id TEXT PK, title, source_path, version, imported_at)` and `question_bank_questions(bank_id TEXT, question_id TEXT, type, prompt, options_json, answer_json, explanation, tags_json, source_ref, PRIMARY KEY (bank_id, question_id))`. Answer keys remain local; cloud never stores these tables. The importer owns population/validation; the daily programme loader does not read this collection.
- Existing tables `settings`, `activity_notes` are preserved untouched; existing GSoC rows stay associated only with this installation's database and account.

### 3.2 Migration safety procedure (mandatory gate)

1. Application startup checks `PRAGMA user_version`: `0` → create fresh v2 schema; `1` → migration required; `2` → continue; anything else → refuse with `DatabaseVersionError` style error.
2. **Verified backup first:** use SQLite's `sqlite3.Connection.backup()` API (WAL-safe, not a raw file copy) under `data/backups/academy-pre-v2-<timestamp>.sqlite3`. Run `PRAGMA integrity_check` on the backup and verify it opens with expected table row counts; abort if anything fails.
3. **Test migration on a database copy:** copy the backup to a temporary/test path and run the exact migration implementation against it. Verify all existing settings (`start_date`), progress rows/timestamps, every quiz attempt (snapshot, answers, result, content/scoring versions, timestamps) and `activity_notes` are preserved; verify new tables/constraints and legacy API behaviour. Run `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
4. **Only then migrate the actual database:** run migration inside one explicit transaction using individual statements (avoid `executescript`, which can implicitly commit), with `PRAGMA foreign_keys` handled correctly around table rebuild. On any error, rollback and leave v1 unchanged; report actionable error. Set `PRAGMA user_version = 2`, enable WAL and `busy_timeout = 5000` for normal operation.
5. **Post-migration verification:** run `integrity_check`/`foreign_key_check`, compare row counts/timestamps against pre-migration snapshot, confirm existing pages/APIs/tests work. Log backup path, not learner data.
6. Tests use fixture v1 databases with settings, multiple completions, full quiz attempts and notes; assert lossless values, revision defaults, legacy API output, backup creation, copy-test verification, failed-migration rollback and fresh-v2 creation.

**Installation and account boundaries:** the existing GSoC Academy `data/academy.sqlite3` belongs to the current installation and its cloud account. Do not merge another learner's database into it or import another learner's progress. Each installation retains its own independent local database and binds to one Supabase `cloud_user_id` on first login (stored in `sync_state`). A different account requires a separate data directory/database; refusal is explicit and never combines learner data.

### 3.3 Content authoring and engineering question bank

- Programmes are local Markdown + JSON packs. The loader is generalised around a manifest describing id/title/schedule/activities/milestones so existing GSoC structure (`programme.json` + weeks) continues to load/validate unchanged, while new packs can use flat days, multi-week or milestone-based layouts. No cloud upload of programme content.
- The engineering question bank is a separate local collection with its own JSON question schema, validation, and importer command (e.g. `python -m academy.question_bank_import <path>`), storing into `question_banks` / `question_bank_questions`. It is not a programme week/day activity and does not alter `programme.json` or GSoC curriculum files. Exact importer schema will be fixed against the bank's real sample data before implementation.

---

## 4. Sync and retry design

### 4.1 Local event creation (minimal, not event sourcing)

- Local SQLite remains authoritative for progress/quizzes.
- Only programmes locally marked shared enqueue outbox events (local intent only). The server independently enforces `programme_visibility.shared = true` and active mutual connection consent; local toggles call `set_programme_visibility` and are not trusted by RLS/RPCs. If a visibility change cannot reach the server while offline, the worker submits the required visibility state before uploading and keeps events blocked/pending if permission is not confirmed.
- **Atomically in the same local transaction** as the state change:
  - Non-quiz completion false→true: update `activity_progress` (`completed=1`, preserve first `completed_at`, revision+1 only on actual state transition) + insert `activity_completed` outbox event with activity `minutes` as `estimated_minutes`. Re-completing an already complete activity creates no event.
  - Undo true→false: update `completed=0`, clear `completed_at`, revision+1 + insert `activity_undone` event.
  - Quiz submission: insert immutable local attempt with `attempt_ref`; if quiz activity was not complete, set completion projection (`completed=1`, first completion timestamp, revision+1); insert one `quiz_attempt_recorded` event per attempt with quiz summary only (no answers/snapshot/explanations).
  - No events for lesson opens, quiz viewing, progress viewing, start-date changes or notes.
- Switching a programme to private: stop enqueuing new events; existing local pending/blocked/unsynced rows are preserved (never auto-deleted) but excluded from upload while the programme is private; call `set_programme_visibility(..., shared=false)` (or queue that change), and dashboard RPCs filter current `programme_visibility.shared=true` under an active connection, so previously uploaded rows are hidden. Server ingestion for a private/unconnected programme returns a permission response and never applies the event. Re-sharing later uses explicit visibility RPC + optional backfill.

Event envelope sent to `ingest_activity_events`:

```json
{
  "schema_version": 1,
  "id": "0193f0c4-... (UUIDv7)",
  "device_id": "0193f0c0-...",
  "device_seq": 142,
  "programme_id": "0193ef00-... (cloud programme UUID)",
  "event_type": "activity_completed",
  "activity_ref": "w05-d01-lesson",
  "activity_type": "lesson",
  "revision": 3,
  "estimated_minutes": 45,
  "occurred_at": "2026-12-24T09:42:11Z",
  "summary": {"title": "Day 1: Python testing", "week": 5, "day": 1}
}
```

Quiz event summary allowlist: `title`, `quiz_id`, `attempt_id`, `score`, `max_score`, `passed`, `percentage`, `content_version`, `scoring_version`, plus week/day. Server validates all types/limits and recomputes/checks percentage/pass consistency where possible.

### 4.2 Offline outbox and retries

- Worker runs as a daemon thread inside the local Flask process (or `python -m academy.sync --once` for tests/debug); no extra service, no inbound ports. Started only when sync is enabled/configured; disabled in default tests.
- Claim batch (e.g. 50 rows ordered by `seq`) in a short write transaction → mark `sending` → release DB lock → HTTP POST via `httpx` with timeouts (connect 5s/read 15s) → short write transaction to mark per-event result. Never hold SQLite transaction during HTTP.
- Triggers: after a local event (wake worker, don't block request), app startup, manual Sync now, timer/backoff, login.
- Results: `accepted`/`duplicate` → `acked`; `superseded` → `acked` (stale event already reflected); `conflict` → `conflict` status shown in Settings; validation rejection → `quarantined` with error (other events continue); `not_shared` (no active mutual connection or server visibility false) → `blocked`, never applied, retried when visibility/connection changes or on manual Sync now.
- Retryable failures (network, timeout, 408/425/429/5xx): keep pending, increment attempts, exponential backoff with jitter (5s → 15s → 60s → 5m → 15m → cap 1h; honour `Retry-After`). Never drop events for being offline.
- 401 → one coordinated token refresh then retry; if refresh fails, mark auth required and stop loop while keeping queue. 403 revoked/wrong device → stop and show actionable message. Restart reclaims stale `sending` rows older than a timeout and re-sends same event IDs (idempotent).
- Single worker lock prevents concurrent sends; local UI shows pending/quarantined/last synced; shared dashboard polls locally, not via Supabase Realtime.

### 4.3 Idempotency, ordering and conflict handling

- **Idempotency:** cloud `activity_events.id` primary key + `(device_id, device_seq)` unique; `quiz_attempts.id = attempt_ref` primary key. Retried batches return `duplicate` and never double count.
- **Single primary device:** only the caller's non-revoked `is_primary` device may ingest events. Normal use therefore has no concurrent edits; outbox sends in `device_seq` order.
- **Ordering/revisions:** each local state change carries per-activity `revision`. Server applies projection when `revision > stored_revision`; equal revision is duplicate if same event, otherwise deterministic tie-break by event ID and returns conflict notice; lower revision is recorded as event but does not roll back projection (`superseded`). All events remain append-only for audit/timeline.
- **Quiz completion handling:** a `quiz_attempt_recorded` event both inserts the attempt summary and (on the first attempt for that quiz) updates the quiz activity's completion projection to `completed=true` with the first attempt timestamp and `revision`. Estimated minutes are counted once from that completion; each additional attempt is only a quiz attempt and does not add minutes.
- **Local vs cloud disagreement (e.g. reinstall/restore/stale DB):** local is authoritative and never silently overwritten. On login/startup an explicit reconcile can compare local state with the learner's own cloud projection; if different, Settings shows the differences with two explicit actions:
  - **Push this device's state:** enqueue corrective events with `revision > cloud revision`.
  - **Restore cloud state:** only on explicit user request, update local completion flags/attempt summary metadata from own cloud projection (lesson content stays local); log action.
  - Normal operation does not auto-merge or auto-delete local progress.
- **Device replacement (explicit, no silent discard):**
  1. New device signs in with the same account and explicitly confirms replacement, calling `begin_device_replacement(old_device_id, new_device_id, ...)`. Old device remains primary and able to sync; new device is created non-primary with `replaces_device_id = old`, and old gets `replacement_requested_at`.
  2. Old device learns of the pending request on sync/status polling and shows a replacement prompt with its local pending outbox count. It drains pending events to cloud; when local outbox has no pending/sending rows it calls `mark_old_device_outbox_drained(old_device_id)`. Pending events stay on old device until acknowledged; nothing is deleted by the server.
  3. New device calls `complete_device_replacement(new_device_id, confirm)` with explicit confirmation. If old has not reported drained, RPC refuses unless `p_confirm_unsynced=true`, after which Settings shows an explicit warning ("old device may have unsynced events; they remain on that device only"). In one transaction server records confirmation, revokes old (`revoked_at`, `replaced_by=new`), and makes new primary. Old gets 403 on later sync but retains its local outbox/events for inspection/export; new device becomes primary.
  4. **Lost/offline old device:** the server cannot read a remote device's local outbox. If the old device cannot be brought online to drain, the new device may only proceed after explicit confirmation acknowledging that unreported local events may remain on the old device; they are never claimed to be transferred or deleted. The old device's local queue is preserved even after its sync token is revoked.
  5. Schema permits multiple historical/revoked devices; only one active primary (`devices_one_primary_idx`).

### 4.4 Historical backfill

- Available only for explicitly shared programmes and only after explicit **Preview → Confirm** consent.
- Preview counts existing completed activities/estimated minutes and quiz attempts per selected programme; no data sent during preview.
- Confirm enqueues outbox rows inside transactions: completion events for currently completed activities and quiz summary events for stored attempts, with original `completed_at`/`submitted_at` timestamps, current local revisions/minutes and one quiz event per attempt.
- Preview/confirm skips items already covered by an acked completion/quiz event for that programme; backfill is intended as a once-per-programme consented import (normally before automatic upload starts).
- Deterministic event IDs (UUIDv5 over cloud user ID + cloud programme ID + activity/attempt reference + `backfill`) prevent duplicate uploads if preview/confirm is repeated or the app crashes mid-backfill; quiz attempt IDs reuse `attempt_ref`.
- No historical undo trail is fabricated; only current completions and stored attempts are summarised.

### 4.5 Authentication and token refresh flow

- Login screen in Settings sends email/password to local Flask only; Flask calls Supabase Auth via `httpx` (`POST /auth/v1/token?grant_type=password`) over HTTPS; returns no tokens to browser. Local Flask session cookie is HttpOnly/SameSite=Strict with CSRF header required on account/sync mutations.
- Access token kept in process memory; refresh token stored via **Python `keyring` targeting Windows Credential Manager** (service keyed by Supabase URL + user ID). If the secure keyring backend is unavailable/locked/fails to write or read, the app fails safely: shows the credential-storage error, disables sync/shared login, keeps local learning working, and **never falls back to plaintext files/SQLite/config**. No tokens in SQLite, config, logs, browser storage or git.
- Single refresh lock shared by request handlers and worker: on proactive expiry or one 401, call refresh endpoint, store rotated refresh token via `keyring` before using new access token, retry once. If process crashes between server rotation and local persistence, user may need to sign in again (documented; acceptable, local data untouched). Network failure during refresh keeps token and retries; `invalid_grant`/revoked session clears access and shows "Sign in to sync".
- Local app and all learning pages work signed out/offline; shared dashboard shows last cached snapshot (labeled stale) or sign-in/offline state.

---

## 5. Security and RLS design

### 5.1 RLS policy table

Enable RLS on every table; default deny; revoke all from `anon`; grant minimal privileges to `authenticated`. Runtime access always uses user JWT; `service_role` only for admin/migrations and never shipped.

| Table | SELECT policy | Write path |
|---|---|---|
| `profiles` | Own row only (`user_id = auth.uid()`). Caller can read own timezone/goal; partner display name/timezone only via dashboard RPC. | Insert via signup trigger or own insert; update only own row with check. Timezone validated against `pg_timezone_names`; default `Asia/Kolkata`. No cross-user access. |
| `learning_connections` | Rows where `user_a = auth.uid()` or `user_b = auth.uid()` (members of own connection). | No direct DML; request/accept/revoke only via security-definer RPCs that set/check consent timestamps for the correct member. Partner cannot accept on another's behalf. |
| `programme_visibility` | Own programme rows only; partner reads no direct rows (dashboard RPC only). | No direct DML; only `set_programme_visibility` RPC requiring programme owner + active connection including caller. |
| `devices` | Own rows only. | Create/claim/replace via device RPCs with `auth.uid()`, explicit confirmation and single-primary rule; partner no access. |
| `programmes` | Own rows only. Partner never directly reads programme metadata/content. | Insert/update/delete owner-only (`owner_id = auth.uid()`), plus upsert RPC validating ownership and server limits; dashboard reads via security definer RPC. |
| `activity_events` | Own rows only. | No direct INSERT/UPDATE/DELETE grants. Insert only through `ingest_activity_events` security definer; caller must own programme, be primary non-revoked device, and have an active mutual connection with `programme_visibility.shared = true`; append-only. Partner access only through dashboard RPC summaries. |
| `activity_progress` | Own rows only. | No direct DML; mutated only inside ingest RPC. Partner only via dashboard aggregates. |
| `quiz_attempts` | Own summary rows only. | No direct DML; insert only inside ingest RPC (`on conflict (id) do nothing`); append-only. Partner only via dashboard aggregates. |

RPC hardening:
- `security definer` functions set `search_path = ''` (schema-qualified names), validate every input type/length/allowlist, derive user identity from `auth.uid()` (never trust supplied `user_id`), check programme ownership, connection membership/active consent, `programme_visibility`, and primary device, and revoke execute from `public`/`anon` before granting `authenticated`.
- **Consent is server-side:** a connection becomes active only when both `user_a_consented_at` and `user_b_consented_at` are non-null and `revoked_at is null`. Either member can revoke. No frontend flag is trusted; all permission checks happen in RLS policies/RPCs.
- `get_shared_overview` / `get_shared_timeline` require caller's profile exists and membership in an active mutual connection; return only the caller and the connected partner, and only programmes where `programme_visibility.shared = true` for that connection and the programme owner is one of the two members. Private/unshared programmes are filtered out before aggregation even if old events exist. No write/delete/update partner endpoints.
- Reject/ignore unknown event summary fields; generic error messages to avoid existence leaks through FK/constraint errors.
- Dedicated Supabase project with public signup disabled; explicit connections mean only mutually consented partners see each other even though the project is controlled. Test accounts are cleaned up/disabled before real accounts connect.

### 5.2 Secrets, privacy and credentials

- Local config stores only Supabase URL + publishable/anon key (not secret under RLS) outside git; refresh tokens via `keyring` Windows Credential Manager (fail closed, no plaintext fallback); local Flask session signing key per install in gitignored `data/`.
- No `service_role`, JWT secret or database password in local app/setup/browser/docs/tests; SQL/admin migrations use Supabase dashboard/admin credentials only.
- `httpx` TLS verification always on; tokens/Authorization headers/passwords never logged.
- Cloud stores no lesson content, notes, quiz questions/answers/explanations/snapshots, raw answers, IP addresses, user agents or tracking telemetry. Only completion, quiz summary, estimated minutes and metadata needed for shared dashboard.
- Existing quiz confidentiality and local protection remain unchanged.

---

## 6. Shared dashboard design

### 6.1 Local backend endpoints
- `GET /api/shared/dashboard?from=YYYY-MM-DD&to=YYYY-MM-DD` — calls Supabase read RPC via stored session, normalises JSON, caches last successful response in `sync_state`; returns `{stale, cached_at}` snapshot when offline; 401/signed-out returns typed `sync_required`.
- `GET /api/shared/timeline?before=...&limit=30` — optional timeline pagination with same auth/cache rules.
- `GET /api/sync/status`, `POST /api/sync/now`, `POST /api/sync/backfill/preview|confirm`, `GET/PATCH /api/programmes/<id>` sharing fields.
- `GET /api/account/session`, `POST /api/account/login|logout`, `PATCH /api/account/profile`.
- Connection/permission endpoints backed by RPCs: request/accept/decline/revoke connection, list connection state, set per-programme visibility; device list/begin replacement/complete replacement; local backend never treats UI flags as authority.
- Programme-scoped learning endpoints (new nested routes) plus existing routes kept as compatibility aliases for default `gsoc-academy` programme. Existing `/api/health`, `/api/settings/start-date`, GSoC response shapes and launcher probes remain working.
- No shared write endpoints; dashboard is read-only.

### 6.2 Frontend components (existing visual language)
- `base.html`: add **Shared** nav item (`/shared`), sync/account status chip in topbar/sidebar, optional programme selector using existing controls.
- New `shared.html` + `static/js/shared.js` + CSS appended to `app.css` using existing cards, chips, status pills, progress bars, icons and responsive grid:
  - Header + privacy notice ("Only completed activities, quiz summaries, estimated minutes, milestones and goals from programmes you explicitly share with an active connection are visible; notes, answers, lessons and private programmes stay local."). Empty state if no active connection or no shared programmes.
  - Refresh button, last-updated/offline/sync status, optional streak.
  - **Daily overview:** per learner today's completed activities, estimated minutes, daily goal progress/status.
  - **Weekly overview:** activities completed, estimated minutes, active learning days, weekly consistency (active days / 7), quizzes attempted/results, programme progress.
  - **Progress comparison:** side-by-side shared-programme progress bars, quiz results, recent milestones; no scores as ranking or leaderboard.
  - **Activity timeline:** reverse-chronological grouped rows, e.g. "Learner B — Completed Git branching · Week 2", "Learner A — Attempted Week 3 quiz · 5/6 (passed)", escaped with `A.escapeHtml`.
  - Poll every 60s only while tab visible, manual refresh, cached snapshot offline. No Realtime.
- `settings.html`/`settings.js`: Account & Sync section (sign in/out, display name, timezone defaulting to Asia/Kolkata, daily goal minutes, device name/status, pending/synced/errors, Sync now, backfill preview/confirm, reconciliation warning with Push local/Restore cloud, device replacement with explicit confirmation + old-device outbox status). Connection section: request partner, accept/decline, revoke, connection status. Per-programme visibility toggles apply only to active connection and are server-validated via RPC. Existing start-date/schedule settings remain.
- `dashboard.js` etc.: add programme context with minimal changes; existing dashboard/curriculum/progress/activity/quiz flows preserved.

### 6.3 Metric definitions implemented in SQL
All metrics use `profiles.timezone` (IANA, default `Asia/Kolkata`) to convert UTC `completed_at`/`submitted_at`/`occurred_at` for day/week/streak boundaries; stored timestamps remain UTC.
- **Completed activities / estimated minutes:** `activity_progress` rows with `completed=true` whose `completed_at` falls in learner's local day/week (`AT TIME ZONE profiles.timezone`); minutes sum `estimated_minutes`. Clearly labelled "estimated" in UI; never presented as time spent.
- **Active days / consistency / streak:** distinct local dates having at least one completed activity (including quiz activity completion); consistency `active_days / 7` for Monday–Sunday week; streak consecutive dates in learner timezone.
- **Daily goal:** completed estimated minutes for programmes visible to the active connection on learner's local date vs `profiles.daily_goal_minutes`; `met = minutes >= target`. Private programmes excluded.
- **Quiz attempts/results:** count/summary from `quiz_attempts` for shared programmes in range (attempts, pass count, latest/best percentage); no answers/history detail exposed.
- **Programme progress:** completed activities from `activity_progress` / `programmes.total_activities` for programmes with `programme_visibility.shared=true` under the active connection; percentage rounded.
- **Milestones:** completed activities with `activity_type='project_milestone'`; title in event summary.
- **Timeline:** recent `activity_events` for shared programmes (completed/quiz events; optionally hide undone noise or show only meaningful completions/attempts).

---

## 7. Revised implementation phases

All phases preserve offline use and existing tests. Each phase has its own tests and acceptance criteria before proceeding.

### Phase 1 — Local multi-programme foundation, content loader and lossless SQLite v2 migration
- **Files:** `academy/db.py`, new `academy/migrations.py`/SQL, `academy/content.py` + programme registry, new `academy/question_bank.py` (importer/schema), `academy/learning.py`, `academy/quiz.py`, `academy/api.py`, `academy/__init__.py`, frontend programme switcher/templates/scripts, tests.
- **Behaviour:** register GSoC unchanged + local Markdown/JSON content packs with flexible schedule shapes; per-programme start date/schedule/progress/quizzes; programme switcher; legacy API aliases and `/api/settings/start-date` still work; v2 schema includes sync/question-bank tables; engineering question bank imported/validated into its own tables with no daily-schedule coupling; **migration gate:** verified WAL-safe backup → test migration on a copy and verify progress, quiz attempts, notes, settings and integrity → only then migrate actual DB transactionally.
- **Tests:** copy-migration preserves every v1 row (settings, progress timestamps, full quiz attempts, notes), rollback on failure, fresh v2, backup verification; programme isolation (same activity IDs across programmes); separate question-bank import/validation; old GSoC API/UI regression suite; strict legacy GSoC content validation unchanged.
- **Acceptance:** existing GSoC app behaves identically offline; second programme and question bank work independently; v1 DB migrates only after verified backup/copy test with all data preserved; unknown schema versions rejected.
- **Risks:** PK rebuild errors, `executescript` implicit commit, hardcoded 12-week validation leaking into new packs, API response drift. Mitigate with backup, copy dry-run, explicit transactions, fixture tests, compatibility tests.

### Phase 2 — Local events/outbox + sharing intent + backfill preparation (no network)
- **Files:** `academy/learning.py`, `academy/quiz.py` transaction/event emission, `academy/events.py`, `academy/outbox.py`, local programme sharing settings/API/UI, tests.
- **Behaviour:** programmes marked locally shared (active-connection intent) atomically enqueue events on completion/undo/quiz attempts; private programmes enqueue nothing; no events for reads/opens/no-op re-complete; revision increments; quiz attempts get stable UUID; deterministic backfill preview/enqueue helper available; ack/prune utilities; undo local semantics preserved (progress hidden as before, revision retained). No cloud authority assumed yet; UI copy states server consent/visibility is required before upload.
- **Tests:** event exactly once per meaningful state change; atomic rollback when event insert fails; payload allowlist contains no answers/snapshot/explanations/notes; private programme produces no outbox rows; toggle to private removes pending rows; backfill preview counts and deterministic IDs idempotent.
- **Acceptance:** no network needed; local learning unchanged; outbox contains correct minimal events for locally shared programmes only; old progress works.
- **Risks:** transaction changes altering timestamps/API outputs; accidental events on GET/read; private events leaking. Use existing tests + explicit event tests.

### Phase 3 — Supabase schema, RLS, RPCs and two-user security verification
- **Files:** new `supabase/migrations/*.sql` (schema, policies, RPCs), SQL verification tests/docs; no application secrets.
- **Behaviour:** final schema from section 2 on the dedicated project; RLS matrix; connection/consent and per-programme visibility RPCs; ingest RPC with idempotency/revision/primary-device/visibility/connection checks; dashboard RPCs; profile/device/programme RPCs; signup disabled. Create **test users only**; do not connect either real account yet. Clean up/disable test users after verification.
- **Tests (two test users, real RLS paths):** unconnected accounts cannot read/write each other; pending/rejected/revoked connections reveal nothing; both-member consent required; visibility defaults private and absent/false rows excluded; partner never direct-selects other's profiles/devices/programmes/visibility/events/progress/quizzes; anon denied; direct DML on events/progress/quizzes/connections/visibility revoked; duplicate event returns duplicate/no double count; undo/stale revision rules; quiz completion/attempt dedupe; dashboard RPC excludes private/unshared/disconnected and rejects non-members; allowlist rejects extra/sensitive keys; no service-role key in app paths.
- **Acceptance:** all RLS/RPC security tests pass on the dedicated project; two test users see only mutually consented, explicitly shared summaries; no privileged key in client; test users removed/disabled before real accounts connect.
- **Risks:** RLS policy gaps, security definer `search_path`, default grants, timezone SQL errors, Supabase migration drift. Apply migrations via admin tooling only; least-privilege grants; cover every deny path with tests.

### Phase 4 — Authentication, `keyring` token storage and initial primary device
- **Files:** `academy/auth_client.py` (`httpx`), `academy/secrets.py` (`keyring` Windows Credential Manager), account/session endpoints, local session/CSRF helper, device registration RPC client, Settings login UI; requirements add `httpx` + `keyring`.
- **Behaviour:** manual account email/password sign-in via local Flask; access token memory only; refresh token in Windows Credential Manager; single-flight refresh with rotated token persistence; logout clears vault; first login binds local DB to one `cloud_user_id`; register the one primary device. If `keyring`/Credential Manager is unavailable or fails, show clear error and disable sync/login token persistence; never write plaintext tokens. Signed-out app fully functional.
- **Tests:** mocked auth HTTP + mocked/fake keyring: login/refresh/401 retry/invalid_grant/network failure; vault unavailable/failure fails closed with no plaintext fallback; token never in responses/logs/DB/config; first login binds account and refuses a different cloud user on same DB; initial device registration/single-primary rule; CSRF check; offline sign-in error doesn't break local API.
- **Acceptance:** survive restart via Credential Manager refresh token; tokens never exposed to browser; secure storage failure is explicit and safe; local learning works signed out/offline; wrong-account binding blocked.
- **Risks:** refresh token rotation crash window (document re-login; no local data loss), keyring unavailable in tests/headless environments (abstract/fake), credential-manager service naming collisions. Use one fixed service namespace per install/Supabase URL and mock in tests.

### Phase 5 — Async sync worker, retries and status

**Status: complete (app-side; no new migration).** Implemented deviations from the original sketch below: the deployed Phase 3 `ingest_activity_events` envelope contains only `id, programme_id, event_type, activity_ref, activity_type, revision, estimated_minutes, occurred_at, summary, attempt_ref` and returns `accepted|duplicate|conflict|invalid|not_owner|not_shared`; there is no `schema_version`, `device_id`, `device_seq`, `superseded` status or separate programme upsert/device-replacement RPC. The worker stores `outbox_events` states `pending|synced|blocked|failed` (in-flight is a short `next_attempt_at` lease), ensures the owner-scoped `programmes` row via PostgREST plus `set_programme_visibility`, then ingests with the exact local event ID. Accepted/duplicate → synced, not_shared/no active mutual connection → blocked, invalid/conflict/not_owner/HTTP 400 → failed, transient/auth/permission errors stay pending with backoff metadata. `Retry-After` is bounded and honoured; pending rows are never deleted.

- **Files:** `academy/sync/worker.py`, `academy/sync/client.py`, `academy/sync/__main__.py`, `academy/account.py` (sync API calls and retry metadata), `academy/auth_client.py` (`Retry-After` parsing), `academy/api.py` (`GET /api/sync/status`, `POST /api/sync/now` and event wake hooks), `academy/static/js/settings.js` (status panel and manual Sync Now), `tests/test_sync.py`.
- **Behaviour:** outbound-only worker batches pending events via `httpx`; requires local shared intent and server-confirmed active connection/visibility (`not_shared` keeps event pending/blocked, not applied); retries/backoff/jitter/Retry-After; 401 refresh once; 403/permission stops or retries while preserving the queue; 400 quarantine; crash recovery reclaims stale leases and re-sends the same event IDs; pending counts/status; manual sync; no blocking local requests; per-thread SQLite WAL connections; owner-scoped programme metadata ensured before events; quiz attempt summary projection rules applied by the server.
- **Tests:** offline/5xx/429 retry schedule; duplicate resend and stale lease reclaim; `not_shared` and visibility/consent blocking; quarantine isolation; auth failure preserves queue; WAL concurrent local writes during sync; worker disabled in default test config; no duplicate uploads after crash/retry; two-user/wrong-account isolation; status/CSRF/UI hygiene; no secret/token exposure.
- **Acceptance:** arbitrary offline/online and kill/restart cycles lose no event and create no duplicates; unshared/private events are never applied; local UI stays responsive; status is accurate.
- **Risks:** SQLite locks, duplicate worker threads, retry storms, token refresh race. Single worker lock, short transactions, coordinated refresh lock.

### Phase 6 — Mutual connections, server-validated programme visibility, backfill and device replacement
- **Files:** cloud programme/connection/visibility RPC wire-up, local API/UI, worker visibility sync, backfill preview/confirm endpoints, device replacement workflow/UI, privacy copy, tests.
- **Behaviour:** explicit partner request → accept/decline → revoke; connection active only after mutual server-side consent. Per-programme visibility toggles call `set_programme_visibility` (require active connection + ownership); absent/false means private; unsharing hides previously uploaded rows via RPC filtering and stops new uploads. Offline/queued visibility intent is reconciled before event upload. Preview → confirm historical completion/quiz summaries with deterministic IDs, original timestamps, no content/notes/answers. Device replacement: old device drains outbox on request; `mark_old_device_outbox_drained`; new device completes with explicit confirmation; if old unreachable, explicit unsynced-events acknowledgement required and old local queue retained; old revoked, new primary in one server transaction. Own-cloud reconciliation offers explicit Push local/Restore cloud only.
- **Tests:** one-sided consent not enough; either learner revoke; partner cannot set other's visibility; private/unshared programme never uploaded/visible; old synced data hidden after opt-out/revoke; backfill idempotent and selected-only; replacement blocked until drained or explicit unsynced confirmation; old device 403 after completion while local queue intact; reconciliation never auto-overwrites; event summaries contain no private fields.
- **Acceptance:** only mutually consented, explicitly shared programme summaries are visible; historical backfill works once without duplicates; device replacement never silently discards unsynced events; wrong account/device cannot write.
- **Risks:** stale local visibility vs server, previously synced rows visibility (always filter current visibility + active connection), duplicate backfill, offline old device semantics. Server-side checks, deterministic IDs, explicit warnings/confirmation tests.

### Phase 7 — Shared dashboard UI + polling
- **Files:** local shared API + cache, `shared.html`, `shared.js`, CSS additions, nav/sync chip, existing page programme-context updates, tests.
- **Behaviour:** shared page for active connected accounts showing daily/weekly overview, programme progress, quiz results, milestones, timeline, estimated minutes, consistency, optional streak, daily goal; timezone buckets from `profiles.timezone` default `Asia/Kolkata`; visible-tab polling every 60s; manual refresh; cached offline snapshot; signed-out/no-connection/no-shared-programmes states; existing visual language preserved; no ranking.
- **Tests:** RPC aggregate fixtures for Asia/Kolkata and other timezones/day boundaries/undo/quiz attempts; API cache/offline/401; escaping/XSS of names/titles; no direct Supabase URL/token in JS; empty/loading/error/offline states; regression tests for existing pages/launcher; private programme absence.
- **Acceptance:** both connected learners see agreed summaries; private/unshared programmes absent; offline shows cached snapshot clearly marked; local app unaffected; UI review matches existing style.
- **Risks:** timezone boundaries, double-counting quiz completion/minutes, XSS, payload shape drift, polling load. SQL fixture tests + query limits + 60s visible-only poll.

### Phase 8 — Hardening and completion
- **Files:** reconciliation UI polish, backup/restore/export docs, docs/README updates, regression/security review.
- **Behaviour:** document account recovery/device replacement (including lost-device unsynced warning), local DB backup/copy-test gate, cloud data opt-out/retention behaviour; final security checklist (no service role, token-hygiene, RLS/consent tests); no new scope/Realtime.
- **Tests:** full suite, end-to-end two-test-user offline→online→offline cycle, security/RLS regression, migration dry-run on a copy of the real installation DB, launcher/regression checks.
- **Acceptance:** release-ready for the two users; all constraints met; known limitations documented.
- **Risks:** scope creep; keep changes minimal and behind existing patterns.

---

## 8. Remaining genuine blockers / prerequisites

No architectural decisions remain open. The following inputs/access are needed for the named work; none prevents starting the local foundation, and the app/DB changes remain gated as described.

1. **Dedicated Supabase project access (Phases 3–4) — completed for the dedicated project:** the operator applied the migrations, disabled public signup, provisioned and removed disposable test users, and verified the remote schema/RLS/RPCs. Email/password login uses only the project URL and publishable/anon key in local non-secret config; app code and tests contain no service-role, database-password or admin token. Any new environment still needs the same operator-only setup, `disable_signup=true`, and test-user cleanup before real accounts connect.
2. **Engineering question-bank sample and field rules (Phase 1 importer):** provide representative source files and confirm question types/option/answer/explanation/tag/image/LaTeX requirements so the separate importer/schema validates real data. The collection is independent of programme days/weeks; exact field mapping cannot be finalised from assumptions.
3. **New programme pack format/examples (Phase 1 loader):** provide or approve sample manifests/Markdown/JSON for the planned MAD1 sprint, DBMS practice, 90-day track and project-milestone programmes so flexible loader validation covers real shapes without altering existing GSoC files.
4. **Execution gate for migrating the real local DB (Phase 1):** ownership is settled (current installation/account, no merging). Once implementation is approved, running the migration on the actual `data/academy.sqlite3` still requires the verified backup + successful copy dry-run + preserved-data/integrity checks; confirm the backup destination is acceptable before that real migration is run.
5. **Credential-manager test environment (Phase 4):** on Windows, verify `keyring` can access Credential Manager under the account that runs the app. Automated tests will fake the vault; if the runtime vault is unavailable the app will fail safely (no plaintext fallback), so this is an environment prerequisite rather than a design blocker.

Not blockers: keyring/httpx dependencies are approved; timezone default is `Asia/Kolkata`; mutual connection schema and RLS boundaries are specified; device replacement and unreachable-old-device acknowledgement are defined; backfill is preview/confirm only.

---

## 9. Summary of final decisions

- Two equal learners; existing local app/UI/curriculum/quiz/launcher preserved; no code implemented yet.
- Programmes private by default; server-side mutual-consent `learning_connections` and per-connection `programme_visibility`; private/unshared programmes fully excluded; content/notes/full quiz history stay local; content sharing out of scope.
- Shared metrics use estimated minutes; daily goal default 90 estimated minutes; active day = at least one meaningful completion; consistency = active days / 7; optional streak; no ranking/surveillance.
- `profiles.timezone` is IANA and defaults to `Asia/Kolkata`; all event timestamps remain UTC and SQL buckets use profile timezone.
- Supabase Auth manually provisioned accounts, email/password; runtime uses `httpx`; refresh tokens only in Windows Credential Manager via `keyring`, failing closed if unavailable; no privileged keys in app/browser.
- One active primary device per account, schema extensible; replacement requires explicit confirmation, attempts old-device outbox drain, revokes old and registers new, and never silently discards pending events.
- Local SQLite source of truth; atomic outbox only for locally shared programmes; server separately validates active connection + visibility; async retries/backoff; idempotent ingest; single-primary device means no normal edit conflicts; explicit reconciliation for restore.
- Polling shared dashboard only (Realtime deferred); optional preview/confirm historical backfill.
- Single lossless SQLite v2 migration with verified backup, copy migration test and data/integrity verification before touching the real database; each installation keeps its own DB/account.
- Dedicated Supabase project: test users and full two-user isolation/consent/private-exclusion/unauthorized-write/dashboard checks before connecting real accounts.
- Markdown/JSON content stays source of truth; loader generalised without changing GSoC structure; engineering question bank has its own collection/importer/schema.
