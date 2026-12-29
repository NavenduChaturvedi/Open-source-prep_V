# LUMORA rebrand verification

The shared Flask and Jinja shell now uses the LUMORA book, path and star. The navy sidebar, teal controls, study cards and sign-in illustration use the existing responsive layout. The app retains its light theme. Dark logo variants support navy backgrounds.

## Scope

- No authentication logic, curriculum content, schema, policies or production records changed. Python edits cover descriptive text, sign-in error wording and desktop branding. Installed Windows shortcuts remain untouched. The setup script uses the new name and icon for future installs.
- The programme named GSoC Academy keeps its title. Historical schema comments, curriculum fixtures, programme keys, the credential service name, browser storage keys and JavaScript namespaces remain in place for compatibility.
- The repository contains no separate registration screen or email templates. The new web manifest supplies icons and metadata. No service worker or offline functionality was added.
- The original brand board was a visual reference. The logo is drawn with SVG paths, including its wordmark. The smallest icons simplify the path for readability. No package dependencies were added.

## Checks

| Check | Outcome |
|---|---|
| Python before template and CSS edits | 201 passed, 58 failed |
| Python after rebrand | 203 passed, same 58 failures by test name |
| JavaScript | 18 passed |
| Browser | Sign-in, dashboard, programme selector, curriculum, progress, mobile navigation and SVG favicon checked with synthetic data |
| Assets | SVG parsing, PNG sizes, ICO frames, manifest references and static routes checked |

The browser preview used the repository's mock Supabase transport, a temporary SQLite database and an isolated test account. Desktop and mobile frames measured 1440 by 900 and 390 by 844. The browser switched to End-term preparation while GSoC Academy stayed available. No production accounts were used. Windows launcher appearance and social-network link previews were not tested on their target platforms.

## Existing test issues

The baseline failures include requests expecting learner pages or data without a signed-in session and legacy sync tests. They were left outside this presentation change. The same failures remained across API (19), frontend (9), migration (1), outbox (2), programmes (2), question bank (2), quiz API (8) and sync (15) tests.

## Created files

- `academy/static/brand/app-icon.svg`
- `academy/static/brand/apple-touch-icon.png`
- `academy/static/brand/favicon-16.png`
- `academy/static/brand/favicon-32.png`
- `academy/static/brand/favicon.ico`
- `academy/static/brand/favicon.svg`
- `academy/static/brand/horizon.svg`
- `academy/static/brand/icon-192.png`
- `academy/static/brand/icon-512.png`
- `academy/static/brand/icon-80.png`
- `academy/static/brand/icon.svg`
- `academy/static/brand/journey.svg`
- `academy/static/brand/logo-dark.svg`
- `academy/static/brand/logo-light.svg`
- `academy/static/brand/logo.svg`
- `academy/static/brand/site.webmanifest`
- `academy/static/brand/social.png`
- `academy/templates/brand.html`
- `tests/test_branding.py`
- `docs/LUMORA_REBRAND.md`

## Modified files

- `README.md`
- `academy/__init__.py`
- `academy/api.py`
- `academy/db.py`
- `academy/learning.py`
- `academy/quiz.py`
- `academy/static/css/app.css`
- `academy/static/favicon.svg`
- `academy/static/js/activity.js`
- `academy/static/js/app.js`
- `academy/static/js/dashboard.js`
- `academy/static/js/markdown.js`
- `academy/static/js/quiz.js`
- `academy/static/js/settings.js`
- `academy/static/js/week.js`
- `academy/sync/__main__.py`
- `academy/templates/activity.html`
- `academy/templates/base.html`
- `academy/templates/curriculum.html`
- `academy/templates/dashboard.html`
- `academy/templates/progress.html`
- `academy/templates/question_bank.html`
- `academy/templates/question_banks.html`
- `academy/templates/quiz.html`
- `academy/templates/settings.html`
- `academy/templates/shared.html`
- `academy/templates/signin.html`
- `academy/templates/week.html`
- `academy/web.py`
- `app.py`
- `docs/SHARED_PLATFORM_ARCHITECTURE.md`
- `launcher.py`
- `setup_windows.bat`
- `setup_windows.ps1`
