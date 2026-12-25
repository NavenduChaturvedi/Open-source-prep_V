# GSoC Academy

A small, local-first learning platform for a 12-week Google Summer of Code preparation curriculum.

The project is deliberately simple: one learner, one Flask process, one SQLite file, and curriculum content kept in Markdown and JSON files.

## Current status

**Phase 0, Phase 1, Phase 2, the Phase 3 frontend, the Phase 4 Windows desktop launcher and the shared-platform foundation (Phases 3–5 of the shared platform proposal) are complete.** The Weeks 1–10 curriculum packs are integrated and validated; Weeks 11–12 remain outlines. Account sign-in, profile settings, initial device registration and outbound asynchronous sync for programmes you explicitly mark shared work with the dedicated Supabase project; partner-sharing UI, backfill, device replacement and the shared dashboard are not implemented yet.

Phase 0 provides:

- The minimal project structure
- A local Python virtual environment and pinned dependencies
- A Flask application factory and `/api/health` endpoint
- The Markdown/JSON curriculum format
- A content loader and validator
- The SQLite schema and database helpers
- Initial automated tests

Phase 1 provides:

- Programme, week, day and activity retrieval endpoints
- Start-date setting and retrieval
- Today's schedule calculation based on the start date
- Catch-up list for incomplete activities from earlier scheduled days
- Manual activity completion and undo
- Basic project milestone grouping and progress
- Automated tests for the learning logic and JSON API

Phase 2 provides:

- Secure quiz retrieval with an allowlisted question/option payload
- Server-side scoring for single-choice, multi-choice, true/false and short-answer questions
- Passing and failing attempts with explanations returned after submission
- Immutable SQLite attempt snapshots with content and scoring versions
- Multiple attempts per quiz and optional submission idempotency keys
- Transactional quiz-attempt storage and activity completion
- Manual completion/undo rejection for quiz activities
- Automated tests for scoring, persistence, confidentiality, validation and API behaviour

Phase 3 provides:

- Server-rendered Jinja page shells and page-specific vanilla JavaScript, with no frontend framework or build step
- Dashboard, Curriculum, Week, Lesson reader, Quiz, Progress and Settings pages
- A safe client-side Markdown renderer with escaped raw HTML, validated links, tables, task lists, fenced code blocks and lightweight syntax highlighting
- Activity completion and undo, quiz submission review, attempt history and retry, week-by-week progress and project milestone views driven by the existing JSON API
- Loading, empty and error states, responsive layouts, keyboard-friendly navigation and accessible form labels
- Frontend/API integration tests, safe Markdown renderer tests and page screenshots

Phase 4 provides:

- A lightweight standard-library Tkinter desktop launcher (`launcher.py`) with GSoC Academy branding, a custom multi-resolution icon, a server status indicator, Start/Open and Stop controls, and inline startup error details
- Child-process management for the existing Flask application using the project `.venv` interpreter, exclusive binding to `127.0.0.1:5000`, readiness polling, clear failure messages, a server log and clean shutdown of only the process it started
- Sensible handling of an already-running instance (reuse it and open the browser without spawning another server) and port conflicts (report the conflict without closing the unrelated application)
- An idempotent Windows setup script (`setup_windows.ps1`, wrapped by `setup_windows.bat`) that checks Python and Tkinter, creates `.venv` if needed, installs runtime dependencies, runs a non-destructive startup check and creates a custom-icon desktop shortcut
- Launcher, setup-script, icon and non-destructive installation-check tests

Shared-platform foundation (Phases 3–5 of `docs/SHARED_PLATFORM_ARCHITECTURE.md`) provides:

- Supabase PostgreSQL schema, RLS policies, security-definer RPCs and two-user verification for profiles, learning connections, programmes, programme visibility and activity events; the committed Phase 3 migration was applied unchanged to the dedicated project with public signup disabled
- Optional manual email/password sign-in through the local Flask app; access tokens stay in process memory only and refresh tokens are stored only in Windows Credential Manager via `keyring`, failing closed without a plaintext fallback
- Account/session endpoints with an HttpOnly, SameSite=Strict local session cookie and `X-CSRF-Token` checks on account and sync mutations; the SQLite workspace binds to the first signed-in cloud user and refuses a different account
- Profile display name/timezone/daily goal updates and initial primary device registration through the `register_device` RPC, with single-primary enforcement and own-row-only reads in PostgreSQL
- Asynchronous outbound sync worker (`academy/sync/`) using only the existing deployed Phase 3/4 RPCs and RLS (no new migration): it uploads allowlisted event summaries only for programmes you explicitly mark shared, confirms an active mutually consented connection and server visibility before ingestion, sends the same event IDs on retry for idempotent duplicate handling, retries transient/network/rate-limit failures with bounded exponential backoff and `Retry-After`, and refreshes an expired session once
- Sync status (`GET /api/sync/status`) and manual Sync Now (`POST /api/sync/now`, CSRF-protected) plus a Settings panel showing pending/blocked/failed/synced counts, last successful sync and current status; pending events are kept across offline periods, failures, restarts, logout and refused account switches, and are marked synced only after server acknowledgement
- No service-role/secret key or cloud admin token in app code, configuration, browser storage, SQLite or repository files; notes, lesson content and quiz answers are never uploaded

Curriculum packs:

- Weeks 1–10 are migrated from the supplied curriculum packs and marked `ready`. Their lessons, overviews, revision sheets, templates and weekly quizzes are in `content/weeks/week-01` … `week-10`.
- Weeks 7–10 required metadata adaptation from the packs' legacy week and quiz formats to the canonical content schema; lesson Markdown, question prompts, options, explanations and answer keys were preserved.
- Weeks 11–12 are `outline` placeholders with no fabricated lesson content. They become ready when real material is authored and reviewed.

Not yet implemented:

- Curriculum content for Weeks 11–12
- Activity notes UI/API: the `activity_notes` table exists in the schema, but there are no notes API endpoints yet, so the Phase 3 reader intentionally omits a notes editor
- Programme sharing/connection management UI, backfill, device replacement and the shared dashboard (shared-platform Phases 6–8); current outbound sync uploads only allowlisted event summaries for programmes marked shared and never downloads shared data
- Non-Windows desktop shortcuts: the automated desktop launcher and setup script target Windows 10/11

## Tech stack

- Python 3.11+ (tested with Python 3.14.6 on Windows 11)
- Flask 3.1.3
- SQLite through Python's standard library `sqlite3`
- Markdown for content and JSON for structured metadata and quizzes
- Jinja templates, HTML, CSS and vanilla JavaScript for the frontend
- Tkinter from Python's standard library for the Phase 4 Windows desktop launcher, and PowerShell for the one-time setup script
- `httpx` for Supabase Auth/PostgREST requests and `keyring` for Windows Credential Manager refresh-token storage in shared-platform account sign-in
- pytest 9.2.0 for Python, frontend integration and launcher tests
- Node.js's built-in test runner (optional) for the Markdown renderer tests; Node is not needed to run the application

Runtime dependencies are Flask, `httpx` and `keyring` (pinned in `requirements.txt`); pytest is the only development dependency. The frontend has no package manager, bundler or build step. The desktop launcher adds no third-party runtime dependency or process-management library. See `supabase/README.md` for Supabase schema/runbook details and the Windows Credential Manager prerequisite.

## Setup on Windows

### One-time desktop setup (recommended)

Double-click `setup_windows.bat` in the project folder, or run PowerShell:

```powershell
cd C:\Users\Lenovo\Projects\GSoC-Academy
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1
```

The setup script:

- Checks that Python 3.11 or newer is installed (through the Python Launcher `py -3` or `python`) and that Tkinter is available
- Creates `.venv` if needed; if a working `.venv` already exists it is reused rather than replaced
- Installs the runtime dependencies from `requirements.txt`
- Verifies the installation with `.\.venv\Scripts\python.exe launcher.py --check`; the check uses a temporary SQLite database and an ephemeral local HTTP server, so it never opens or modifies `data/academy.sqlite3`
- Creates or updates the `GSoC Academy` shortcut on the Windows Desktop, targeting `.venv\Scripts\pythonw.exe` with `launcher.py` as its argument and `assets\gsoc-academy.ico` as its icon

The setup is safe to run again: it keeps the existing virtual environment and learner data, reinstalls or confirms dependencies, and overwrites only the desktop shortcut. After setup, launching the academy does not require PowerShell or a terminal.

### Manual development setup

Open PowerShell and run:

```powershell
cd C:\Users\Lenovo\Projects\GSoC-Academy
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

If PowerShell blocks the activation script, use the virtual environment's Python directly instead:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

All remaining commands can then use `.\.venv\Scripts\python.exe` in place of `python`.

## Run the application

### From the desktop shortcut (normal use)

Double-click the `GSoC Academy` shortcut on the Desktop. The launcher window opens and automatically:

1. Checks whether GSoC Academy is already running on `127.0.0.1:5000`.
2. If not, starts the existing `app.py` as a child process with the project `.venv` interpreter, bound only to `127.0.0.1`.
3. Waits until the local server responds before opening `http://127.0.0.1:5000/` in the default browser.
4. Leaves the learning interface in the browser; the launcher stays open with a status indicator and controls.

Launcher controls and behaviour:

- **Start & Open Academy** starts the local server (if stopped), waits for readiness and opens the browser. Once running, the primary button becomes **Open in Browser**.
- **Stop Academy** stops only the server process this launcher started. If GSoC Academy was already running before the launcher opened, the launcher reuses it, opens the browser, and disables Stop so it never closes an unrelated or externally started process.
- **Closing the launcher window** stops the child server it started before exiting. The "X" button is a clean shutdown; closing the browser tab alone does not stop the server.
- If `127.0.0.1:5000` is already used by another application, the launcher shows a clear error and does not start a second server or close that application.
- Startup failures show the exit code and the last server output in the window, with a **View server log** link. The log is written to `data/launcher-server.log` (ignored by Git with the other local data).
- The launcher only talks to `127.0.0.1`; it has no cloud, account or telemetry features.

The launcher also supports `--no-browser` and `--no-auto-start` for diagnostics, and `.\.venv\Scripts\python.exe launcher.py --check` for the non-destructive installation check used by setup.

### Manually in a terminal

```powershell
python app.py
```

Then open [http://127.0.0.1:5000/](http://127.0.0.1:5000/) for the dashboard. The health check is at [http://127.0.0.1:5000/api/health](http://127.0.0.1:5000/api/health) and should return:

```json
{"status":"ok"}
```

Stop the server with `Ctrl+C`.

On first run, the application creates `data/academy.sqlite3`. The application binds only to `127.0.0.1` and has no authentication, so do not expose it to a network.

The curriculum content directory defaults to `content/` and can be overridden with the `CONTENT_DIR` Flask configuration value (useful for tests). Content is validated lazily and cached in memory when an endpoint needs it. If the content pack is missing or invalid, curriculum endpoints return `503` with error code `content_unavailable`; `/api/health` works regardless.

The real pack currently has Weeks 1–10 ready and Weeks 11–12 as outline placeholders. Ready days use the source pack's lesson, exercise and review activities referencing the daily Markdown file, and Day 7 of each ready week also carries that week's quiz activity so the safe quiz summary is available through `/api/activities/<activity_id>` and the quiz can be retrieved by its quiz ID.

## Frontend

The frontend is server-rendered as small Jinja page shells and enhanced with page-specific vanilla JavaScript. Every value and progress indicator comes from the existing `/api/*` endpoints; the frontend never invents state or calculates authoritative quiz scores.

| Page | Route | What it shows |
|---|---|---|
| Dashboard | `/` | Welcome, overall curriculum progress, ready versus outline weeks, completed activities, today's schedule, upcoming activities, catch-up activities and project milestone progress where projects are configured |
| Curriculum | `/curriculum` | All 12 weeks with number, title, description, completion progress, activity count and ready/outline status; only ready weeks link through |
| Week | `/weeks/<week_number>` | Week overview, learning objectives, seven days, daily progress, activities per day, estimated durations and related project/resources |
| Lesson reader | `/activities/<activity_id>` | Safely rendered Markdown lesson content, code highlighting and copy buttons, previous/next activity navigation, completion and undo, day/week/project sidebars and an unavailable state for outline activities |
| Quiz | `/quizzes/<quiz_id>` | Single-choice, multiple-choice, true/false and short-answer questions; answers and explanations stay hidden until submission; server-scored result review, attempt history and retry |
| Progress | `/progress` | Overall completion, week-by-week progress, activity completion, quiz attempts and results, and project milestones |
| Settings | `/settings` | Start-date configuration through the existing settings endpoint, current schedule summary and basic local workspace information |

Frontend notes:

- **No notes editor:** personal activity notes are not exposed by the existing API, so the reader does not display a notes form. The database table remains reserved for a future notes feature.
- **Outline weeks:** Weeks 11–12 are visible in the curriculum and week views, but their activities are disabled placeholders and cannot be opened, completed or attempted.
- **Safe Markdown:** `academy/static/js/markdown.js` escapes raw HTML, validates link URLs, supports headings, paragraphs, emphasis, lists, task lists, tables, blockquotes, horizontal rules, inline/fenced code and lightweight syntax highlighting for common languages.
- **Quiz behaviour:** the form uses the allowlisted quiz payload, posts answers to the existing attempts endpoint with a stable `submission_id`/`Idempotency-Key`, disables repeat submission while a request is in flight, and shows previous attempts newest first. Answers, correct options and explanations are only rendered from the server response after submission.
- **Projects:** `content/programme.json` currently defines no projects, so project sections show a clear empty state. The project UI reads `/api/projects` and was also verified against a temporary project-bearing content pack.
- **Start dates:** changing the start date on the Settings page only shifts the schedule; completed activities and quiz attempts are preserved by the backend.

### Screenshots

Captured from a temporary local learner database using the real Weeks 1–10 content (responsive 800 px browser viewport):

| Page | Screenshot |
|---|---|
| Dashboard | [dashboard.png](docs/screenshots/dashboard.png) |
| Curriculum | [curriculum.png](docs/screenshots/curriculum.png) |
| Week 1 | [week-1.png](docs/screenshots/week-1.png) |
| Lesson reader | [lesson-reader.png](docs/screenshots/lesson-reader.png) |
| Quiz (before submission) | [quiz.png](docs/screenshots/quiz.png) |
| Quiz result and explanations | [quiz-result.png](docs/screenshots/quiz-result.png) |
| Progress | [progress.png](docs/screenshots/progress.png) |
| Settings | [settings.png](docs/screenshots/settings.png) |

## Run the tests

```powershell
python -m pytest
```

The suite covers:

- Loading a complete 12-week / 84-day content pack
- Outline versus ready-week rules
- Missing, empty and unsafe content paths
- Flexible daily minute warnings
- Duplicate activity and quiz IDs
- Quiz definitions for all four supported question types
- Project metadata and milestone scheduling
- The content-validation CLI
- Flask health endpoint and database creation
- SQLite schema, constraints, versioning and request-scoped connections
- Start-date validation, storage and persistence
- Schedule boundaries, week transitions and today's day calculation
- Catch-up filtering for ready weeks and completed activities
- Manual completion, idempotent re-completion, undo and outline-week rejection
- Project milestone grouping and progress
- All Phase 1 JSON endpoints, including error responses and quiz-answer safety
- Quiz scoring for every question type, pass/fail thresholds and short-answer normalization
- Malformed quiz submissions, invalid question IDs and invalid option IDs
- Answer-key confidentiality before submission and explanations after submission
- Attempt persistence, snapshots, multiple attempts and historical immutability
- Idempotent quiz submissions and idempotency conflicts
- Quiz activity completion rules through the API and learning logic
- Frontend page shells, asset links, dynamic route escaping and active navigation
- Dashboard loading with and without a start date, and curriculum/week outline restrictions
- Lesson reader Markdown rendering and completion/undo flows
- Safe Markdown rendering and dangerous-link/raw-HTML rejection in the Node test suite
- Quiz retrieval confidentiality, submission, idempotency, review and attempt history flows
- Progress aggregation, project milestones and start-date changes preserving progress
- Launcher probing (not running, GSoC Academy, foreign service on the port)
- Starting and stopping a managed child process, readiness waiting, startup failure log reporting and timeout cleanup
- Reusing an already-running academy instance and leaving an unrelated application on the port untouched
- Missing `.venv` and missing `app.py` error messages
- Launcher window state transitions, error display, browser opening, auto-start and cleanup on close
- Custom icon validity, setup-script coverage and the non-destructive `launcher.py --check` installation check
- Shared-platform account sign-in/out, CSRF checks, keyring failure handling, workspace binding and device registration flows
- Outbound sync offline/online recovery, duplicate delivery, backoff/`Retry-After`, expired-session refresh, revoked or partial sharing, private-programme exclusion, stale leases, restart/logout queue preservation, two-user isolation and status/UI hygiene

`tests/test_frontend.py` uses Flask's test client and temporary content packs to exercise the same API flows used by the page scripts. `tests/test_launcher.py` exercises the launcher's process management against fake local HTTP servers and temporary scripts, and includes Tkinter window tests that skip only when no Tk display is available; those tests never start a server on port 5000 or touch `data/academy.sqlite3`. `tests/test_account.py` and `tests/test_sync.py` use in-memory fake Supabase HTTP transports and fake credential stores, so they never touch the network, Windows Credential Manager or real learner data. The Markdown renderer tests live in `tests/js/markdown.test.mjs` and use Node's built-in test runner. Pytest invokes that Node suite automatically when `node` is available and skips it otherwise; it can also be run directly:

```powershell
node --test tests/js/markdown.test.mjs
```

## API endpoints

All responses are JSON. Request dates use strict `YYYY-MM-DD` format.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/programme` | Programme overview with week summaries, progress, projects and start date |
| `GET` | `/api/weeks/<week_number>` | One week with its seven days, activities and progress |
| `GET` | `/api/days/<day_number>` | One global day (1–84) with activities and progress |
| `GET` | `/api/activities/<activity_id>` | One activity; includes Markdown `content` for ready-week file activities |
| `GET` | `/api/settings/start-date` | Read the start date (`null` if unset) |
| `PUT` | `/api/settings/start-date` | Set or replace the start date with `{"start_date": "YYYY-MM-DD"}` |
| `GET` | `/api/today` | Today's scheduled day; optional `?date=YYYY-MM-DD` override |
| `GET` | `/api/catch-up` | Incomplete ready-week activities from earlier scheduled days; optional `?date=YYYY-MM-DD` |
| `POST` | `/api/activities/<activity_id>/complete` | Manually complete a ready-week non-quiz activity (idempotent) |
| `DELETE` | `/api/activities/<activity_id>/complete` | Undo a non-quiz completion (idempotent) |
| `GET` | `/api/quizzes/<quiz_id>` | Safe quiz-taking payload for a ready-week quiz |
| `POST` | `/api/quizzes/<quiz_id>/attempts` | Submit answers, score on the server and store an attempt |
| `GET` | `/api/quizzes/<quiz_id>/attempts` | List stored attempts for a ready-week quiz, newest first |
| `GET` | `/api/attempts/<attempt_id>` | Read one stored attempt |
| `GET` | `/api/projects` | All projects grouped with milestones and progress |
| `GET` | `/api/projects/<project_id>` | One project with milestones and progress |
| `PUT` | `/api/programmes/<programme_id>/visibility` | Set the local sharing intent with `{"shared": true|false}`; upload happens only when signed in and a server-confirmed active connection is available |
| `GET` | `/api/sync/status` | Outbound sync state and pending/blocked/failed/synced counts, last successful sync and safe error summary |
| `POST` | `/api/sync/now` | CSRF-protected manual sync request; queues a background pass or runs one inline pass when no background worker is running |

### API behaviour notes

- **Start date required:** `/api/today` and `/api/catch-up` return `409` with code `start_date_not_set` until a start date is stored.
- **Today status:** `/api/today` returns `status` as `before_start`, `active`, or `after_end`, with `day_number` and `day` when active.
- **Catch-up:** only activities from ready weeks are included; outline-week activities are never completable. The response includes `through_day` (the last earlier programme day considered).
- **Completion:** only ready-week activities can be completed or undone. Outline-week attempts return `409` with code `activity_not_available`. For quiz activities, manual completion and undo return `409` with code `quiz_submission_required`; a valid quiz attempt completes the activity transactionally instead. Completing an already-complete non-quiz activity keeps its original `completed_at`. Undoing something not complete succeeds without error. Changing the start date never clears progress.
- **Project progress:** milestones are grouped by project from `programme.json`; `progress` reports `completed`, `available` (scheduled in ready weeks), `total` and rounded `percent`.
- **Quiz confidentiality:** activity, programme, week, day, catch-up and today responses expose only a safe quiz summary (`id`, `title`, `pass_percentage`, `question_count`). Before submission, quiz retrieval exposes only `id`, `title`, `pass_percentage`, `question_count`, `max_score`, `activity_id`, `week`, `day` and each question's `id`, `type`, `prompt`, `points` and option `id`/`text`. Answer keys, accepted answers and explanations are never returned before submission; explanations and correct answers are returned after submission.
- **Quiz submission:** send `{"answers": {"<question_id>": <answer>}}` where single-choice answers are option ID strings, multi-choice answers are lists of unique option IDs, true/false answers are JSON booleans, and short-answer answers are strings. Missing questions are treated as unanswered and score zero. Unknown question IDs, invalid option IDs and wrong answer types return `400` with code `invalid_answers`. Unknown top-level fields such as client-provided `score` or `passed` return `400` with code `invalid_request`.
- **Scoring (v1):** each correct question earns all of its `points`; multi-choice has no partial credit. A short answer is compared case-insensitively after Unicode NFKC normalization, trimming, and collapsing internal whitespace. An attempt passes when `score * 100 >= pass_percentage * max_score`. `percentage` is rounded to two decimal places.
- **Quiz attempts:** each successful submission returns `201` with the attempt and completes the quiz activity (any valid attempt completes it, whether passing or failing). The stored quiz snapshot, submitted answers, scoring result, content version (`sha256:` of the canonical quiz snapshot), scoring version (`1`) and UTC timestamp remain unchanged. There are no update or delete attempt endpoints. Attempts can be submitted repeatedly without a submission key to create multiple attempts.
- **Idempotency:** send a stable `Idempotency-Key` header or `submission_id` field (if both are sent they must match) to make retries safe. Repeating a key with the same quiz and answers returns the existing attempt with `200` and does not insert a duplicate; reusing it with different answers returns `409` with code `idempotency_conflict`. Without a key, every valid `POST` creates a new attempt.
- **Quiz errors:** unknown or non-ready quiz IDs return `404` with code `quiz_not_found`; unknown attempt IDs return `404` with code `attempt_not_found`; malformed JSON returns `400` with code `invalid_json`.
- **Error format:** errors have the shape `{"error": {"code": "machine_code", "message": "Human-readable message"}}`.
- **Status codes:** `400` invalid input, `404` unknown resource, `409` state conflict (missing start date, non-completable activity, quiz submission required or idempotency conflict), `503` curriculum content unavailable.

### Quiz API example

Retrieve a quiz without leaking its answer key:

```http
GET /api/quizzes/quiz-w01
```

```json
{
  "id": "quiz-w01",
  "title": "Week 1 check",
  "pass_percentage": 70,
  "question_count": 4,
  "max_score": 6,
  "activity_id": "w01-d01.quiz",
  "week": 1,
  "day": 1,
  "questions": [
    {
      "id": "q1",
      "type": "single_choice",
      "prompt": "Which command shows the working tree status?",
      "points": 2,
      "options": [
        {"id": "a", "text": "git log"},
        {"id": "b", "text": "git status"}
      ]
    }
  ]
}
```

Submit answers:

```http
POST /api/quizzes/quiz-w01/attempts
Content-Type: application/json
Idempotency-Key: optional-stable-key

{
  "answers": {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": true,
    "q4": "git status"
  }
}
```

A new passing attempt returns `201` (only the first question is shown here):

```json
{
  "id": 1,
  "quiz_id": "quiz-w01",
  "content_version": "sha256:...",
  "scoring_version": 1,
  "submitted_at": "2026-12-24T10:00:00Z",
  "score": 6,
  "max_score": 6,
  "percentage": 100.0,
  "passed": true,
  "pass_percentage": 70,
  "answers": {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": true,
    "q4": "git status"
  },
  "questions": [
    {
      "id": "q1",
      "type": "single_choice",
      "prompt": "Which command shows the working tree status?",
      "submitted_answer": "b",
      "answered": true,
      "correct": true,
      "points_awarded": 2,
      "points_possible": 2,
      "explanation": "git status reports the working tree and index.",
      "correct_answer": "b"
    }
  ]
}
```

## Validate curriculum content

```powershell
python -m academy.validate_content content
```

The command prints warnings and errors, then exits with code `0` on success or `1` on failure.

The real content pack validates successfully and finishes with `OK: 12 weeks, 233 activities, 10 ready, 2 outline.` Weeks 1–10 are ready and Weeks 11–12 are outline placeholders. In Weeks 1–4, Day 7 adds a 10-minute weekly quiz activity to the existing 90-minute lesson/exercise/review trio, so the validator reports four planning warnings for those days (100 minutes versus the 90-minute target). Weeks 5–10 fit each weekly quiz within the 90-minute Day 7 plan, so there are no additional duration warnings. These warnings are intentional and do not prevent loading. The Markdown/JSON format is documented in [content/README.md](content/README.md) and exercised by the test suite.

## Project structure

```text
GSoC-Academy/
  app.py                       Entry point: python app.py
  launcher.py                  Windows Tkinter desktop launcher (Phase 4)
  setup_windows.ps1            Idempotent Windows setup script (Phase 4)
  setup_windows.bat            Double-click wrapper for setup_windows.ps1
  requirements.txt             Runtime dependency
  requirements-dev.txt         Development dependencies
  .gitignore
  README.md
  assets/
    gsoc-academy.ico           Multi-resolution Windows shortcut/window icon
    gsoc-academy.png           256 px launcher brand asset
    gsoc-academy-80.png        80 px launcher header asset
  academy/
    __init__.py                Flask application factory
    api.py                     JSON API blueprint (Phases 1–2)
    web.py                     Page shell blueprint (Phase 3)
    content.py                 Content loader, models and validator
    learning.py                Schedule, manual completion and project progress logic
    quiz.py                    Quiz scoring and attempt persistence logic
    validate_content.py        Validator command-line entry point
    db.py                      SQLite connection and schema helpers
    migrations.py              Non-destructive local SQLite schema migrations
    account.py                 Account/session, CSRF, sync binding and device registration service
    auth_client.py             Supabase Auth/PostgREST HTTPS client
    outbox.py                  Local outbox event creation, validation and summary helpers
    secrets.py                 Keyring-only refresh-token storage (fail closed)
    schema.sql                 Version 1 database schema
    schema_v2.sql / schema_v3.sql  Shared-platform local schema additions
    sync/                      Phase 5 outbound sync worker, client and `--once` CLI
    templates/                 Jinja page shells and shared layout
    static/
      css/app.css              Design system and page styles
      js/app.js                Shared API, escaping, UI-state and navigation helpers
      js/markdown.js           Safe Markdown renderer and syntax highlighter
      js/dashboard.js          Dashboard page script
      js/curriculum.js         Curriculum page script
      js/week.js               Week page script
      js/activity.js           Lesson reader page script
      js/quiz.js               Quiz page script
      js/progress.js           Progress page script
      js/settings.js           Settings page script
      favicon.svg
  content/
    README.md                  Curriculum file format and authoring rules
    programme.json             Programme definition (12 weeks)
    weeks/
      week-01/ … week-10/      Ready curriculum packs and weekly quizzes
      week-11/ … week-12/      Outline placeholders only
  supabase/
    README.md                  Phase 3–4 database files, status and remote runbook
    migrations/                Committed Phase 3 and Phase 4 SQL migrations
    tests/                     SQL security tests and Phase 3 remote verifier
  docs/screenshots/            Page screenshots captured during Phase 3 verification
  tests/
    conftest.py                Temporary 12-week content pack builder
    support.py                 Shared helpers for tests
    test_content.py            Content format and validator tests
    test_db.py                 Database helper and schema tests
    test_app.py                Flask foundation tests
    test_learning.py           Learning logic tests
    test_quiz.py               Quiz scoring and persistence tests
    test_quiz_api.py           Quiz and attempt API tests
    test_api.py                Phase 1 API endpoint tests
    test_frontend.py           Phase 3 page-shell, escaping and frontend/API flow tests
    test_launcher.py           Phase 4 launcher, setup-script, icon and install-check tests
    test_account.py            Shared-platform auth, keyring, CSRF, binding and device tests
    test_phase4_migration.py   Phase 4 migration static security checks
    test_outbox.py             Local outbox, visibility and private-programme exclusion tests
    test_sync.py               Phase 5 outbound sync, retry, retry-after, restart and UI tests
    js/markdown.test.mjs       Safe Markdown renderer tests (Node test runner)
  data/                        Created at runtime (SQLite database + launcher log); ignored by Git
```

The Phase 3 frontend has no build step: `web.py` renders the page shells in `academy/templates/`, and the scripts in `academy/static/js/` fetch and update data through the existing `/api/*` endpoints.

The Phase 4 launcher is deliberately separate from the Flask application: `launcher.py` starts `app.py` as a child process with `.venv\Scripts\python.exe`, probes the existing `/api/health` and `/api/settings/start-date` endpoints to confirm readiness and identify an existing GSoC Academy instance, and writes server output to `data/launcher-server.log`. It does not change any API route, database schema or dependency.

## Database

The SQLite database is created at `data/academy.sqlite3`.

| Table | Purpose |
|---|---|
| `settings` | Small key/value settings, such as the learner's start date (`start_date`) |
| `activity_progress` | One row per completed activity |
| `quiz_attempts` | Historical quiz attempts with content version, scoring version, full quiz snapshot, submitted answers and scoring result |
| `activity_notes` | Reserved for future personal notes; no API or UI is implemented yet |
| `programmes` | Independent local programme metadata, including `cloud_programme_id` and local `shared` intent |
| `outbox_events` | Local pending/synced/blocked/failed event queue containing only allowlisted learning-event summaries |
| `sync_state` | Non-secret local sync metadata, including the bound `cloud_user_id`, cached email/profile/device display name and device id (never tokens) |

Phase 2 uses the existing version 1 schema without changes: `quiz_attempts` already has all required columns. Attempts are insert-only through the application; no endpoint updates or deletes them. The optional idempotency key is stored in `result_json` and checked inside the `BEGIN IMMEDIATE` write transaction that also inserts the attempt and completes the quiz activity. The curriculum itself is never copied into SQLite. The shared-platform local foundation migrates existing databases to version 3 through `academy/migrations.py` without changing existing learner data, and account sign-in stores only the non-secret `sync_state` metadata above locally. Schema versioning uses SQLite's `PRAGMA user_version`. Outbox rows are never deleted automatically and are marked `synced` only after the server acknowledges the exact event ID.

### Backup

Stop the application, then copy `data/academy.sqlite3` to a safe location. To reset all learner progress, stop the application and delete that file; it will be recreated on the next run.

## Scope and constraints

- **Curriculum first:** writing and verifying 84 daily sessions is separate educational work from software development. The software estimate does not include authoring the curriculum.
- **Flexible schedule:** 90 minutes per day is a target; days that differ only produce a validation warning. There is no automatic rescheduling, and late completion never changes future days.
- **Protected quiz answers:** answer keys stay server-side. Quiz retrieval is allowlisted, scoring happens on the server, and attempt snapshots are stored in SQLite. The frontend only reveals correct answers and explanations from the server's post-submission response and guards against duplicate submissions.
- **No extra infrastructure for the local learning app:** the original single-user learning flow needs no account, PostgreSQL, Docker, cloud deployment, AI tutor, time tracking, ORM, CSS framework, frontend framework or frontend build chain. Optional shared-platform sign-in talks only to the dedicated Supabase project using the public URL/publishable key; local learning remains fully functional signed out or offline.
- **Launcher scope:** the Phase 4 desktop launcher uses only the Python standard library (Tkinter, subprocess, urllib, webbrowser); it binds nothing itself, starts only the project's existing Flask app on `127.0.0.1:5000`, and stops only the child process it owns.
