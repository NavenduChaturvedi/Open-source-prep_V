# Multi-curriculum release review

## End-term import

On December 29, 2026 the linked Supabase project recorded migrations
20261231000000 and 20261231000001. A read-only check confirmed one End-term
assignment for Navendu, starting December 30, with 11 days, 60 activities and
36 sets. Do not replay the insert-only import. The December 30 history gap
below remains open. Hosted sign-in and persistence require separate validation.

## Phase D preflight (historical)

**Read-only review complete. Rollout remains on hold.** Supabase confirmed
read-only transactions on the linked project. The review inspected migration
history and database definitions only. No learner rows were read, no data or
permissions changed, and no deployment took place.

- Six migrations through December 29 were recorded. Objects from both December
  30 migrations were present without matching history entries. Reconcile the
  schema and history before deciding which SQL still needs to run.
- The 17 existing public RPC bodies checked matched the repository after
  whitespace normalization. The December 31 assignment table and listing
  RPC were both absent.
- Existing shared-read policies allow authenticated curriculum reads without
  checking assignment. Resolve that policy decision before claiming database-wide
  isolation. Confirm the deployed administrator allowlist separately.

Authenticated assignment changes, learner isolation, persistence and browser
journeys remain unverified on Supabase. The next content task is End-term
preparation. Its scope is pending. No curriculum was imported or assigned.

## Local remediation update

**Hold rollout pending staging.** The original audit below is a historical baseline.
See the [current API contract and staging checklist](CLOUD_FIRST_MIGRATION.md#assignment-api-contract).
All three legacy routes now check the local account binding, cloud mapping and
assignment. The two visibility writes require CSRF. Shared visibility uses the
account service and waits for cloud approval before changing local intent.
Unscoped curriculum aliases now return the same selection error instead of
empty schedules or project lists. The browser requires an explicit choice.

| Isolated run | Passed | Failed |
| --- | ---: | ---: |
| Before remediation | 184 | 69 |
| Targeted authentication, access, admin, sync and storage checks | 40 | 0 |
| Full Python suite after remediation | 200 | 59 |
| Migration tests, included in the Python suite | 21 | 1 |
| Node tests, including four dashboard and selection cases | 17 | 0 |

The final failure set is a subset of the original 69. The ten account cases
below now pass, including three renamed to describe the authenticated contract.
Six new Python cases passed. No existing test was skipped or deleted.
The other 59 entries below remain open. Of those, 44 assume the previous
local API or public page behavior, including the migrated SQLite API test.
Fifteen sync tests now have synthetic mappings and pass the assignment lookup
but stop at cloud curriculum operations their sync fixture does not implement.
They assume cloud actions also produce legacy SQLite queue events. A separate
test verifies an existing local event through the worker and mock transport.
It does not establish that cloud writes enqueue legacy events.

These are Flask, test-double, SQLite and Node DOM-fixture results. No hosted
Supabase project, real browser, production credentials or live learner data
were used. The PostgreSQL checks below belong to the earlier audit.

## Original review before remediation

**Hold rollout.** This review covers expected behavior, local database permissions and regressions. It does not certify the production environment or rule out privilege escalation or cross-learner exposure.

## Findings by release impact

- **High, open.** Assignment enforcement is established for the main Flask learning routes only. The December 30 migrations describe shared authenticated curriculum reads and learner-owned settings and attempts. The new migration governs the junction table and listing RPC. It does not replace those prior contracts. End-to-end assignment enforcement across Supabase and the app remains unverified. Treat this as a release requirement.
- **High, open.** Both visibility mutations use the local programme registry and SQLite sharing state. The shared variant also calls the account service. Neither uses the new assignment helper. Internal outbox status allows an optional programme filter and returns a local summary. These older paths do not establish per-learner assignment checks. No changes to their behavior were made.
- **High, fixed locally.** PostgreSQL rejected the RPC's outer ORDER BY because the query aggregates rows. Sorting now occurs only inside jsonb_agg. The full migration chain compiled in the local fixture.
- **High, fixed locally.** Dashboard detail and navigation could select different programmes. Both now use the same stored selection, checked against the returned list. The card action persists selection and reloads using the existing switcher convention. Assignment-list errors now show a failure. Cards use the returned day count. Question-bank calls keep their existing global routes.
- **Medium, fixed locally.** The app.py entry point now supplies ADMIN_USER_IDS from the server environment. Assignment errors no longer forward upstream body text or unexpected exception details. Only synthetic responses were tested.
- **Medium, open.** Missing-ID behavior varies by legacy route. No real curriculum payload is expected without a selection. Existing empty-state contracts were retained, including the explicit test for /api/today.

## Migration and administrator checks

The new table declares a composite primary key on (owner_id, programme_id), two non-null UUID foreign keys and RLS. SELECT for authenticated uses owner_id = auth.uid(). The migration revokes table privileges from PUBLIC, anon and authenticated, then grants authenticated SELECT. The listing function takes no owner parameter, fixes search_path to the empty string, qualifies application objects and filters on a.owner_id = auth.uid(). It revokes generic execution and grants authenticated execution. The identity comes from Supabase claims, independent of SECURITY DEFINER.

PostgreSQL 18.6 loaded all nine migration files in a rolled-back transaction on a disposable loopback server. Synthetic auth.users and auth.uid() substituted for Supabase Auth. The authenticated role was neither superuser nor BYPASSRLS, and row_security_active returned true. Two synthetic identities saw 2 and 0 rows respectively, with matching RPC lists. Authenticated SELECT was true, combined INSERT/UPDATE/DELETE privilege false, and anon execution false. This does not verify hosted grants, service-role access, real token validation or PostgREST behavior.

POST and DELETE /api/admin/assignments derive the actor from the Flask session. Both account helpers call _require_admin before creating the privileged client. Missing or empty configuration yields no administrators. The request owner identifies only the target. The service credential is used in backend headers. No service-role variable references were found in static assets or templates. Tests covered an absent list, a configured non-member, admin success and sanitized failures for both methods. These tests use an injected session and mocked HTTP. They do not certify all possible runtime responses or live session revocation.

## Endpoint coverage

| Route family under /api | Review result |
| --- | --- |
| GET programmes and programme metadata | List uses caller RPC. Metadata checks authenticated assignment by programme ID. |
| GET programme, weeks, days, activities, projects and project detail | Scoped routes call _cloud_curriculum with session identity and route ID. It checks assignment before list_curriculum. |
| GET today and catch-up | Same scoped check. Unscoped calls return an empty no_curriculum state. Project list returns an empty list without an ID and project detail returns 404. |
| GET and PUT settings/start-date | Same check. RPCs receive the selected programme and use caller identity. |
| POST and DELETE activity completion | Same check. Activity is resolved within the curriculum. Writes use session identity and activity UUID. The progress read depends on owner RLS and maps by activity ID, without a programme filter on the progress query itself. |
| GET quiz, POST and GET quiz attempts | Same check. Quiz UUID comes from the selected curriculum. RPC calls use learner credentials. Attempt list filters on caller and quiz. Individual attempt detail always returns 404. |
| PUT programme visibility, PUT shared programme visibility, GET internal/outbox | Exceptions described above. |
| Question banks | Separate global resource in the existing API. No curriculum assignment guarantee inferred. |

Most other missing-ID aliases return 400. No production data, settings, progress or quiz history were changed. Full authenticated tests of persistent writes, quiz grading and history, reassignment, separate users and service-role operations remain necessary in staging. The newly added assignment SQL file is untracked in the working tree. Include it in the release changeset.

## Regression evidence

The 69 cached pytest node IDs match all three failure sets exactly. Isolated copies excluded local .env and learner databases. Python network calls were blocked. No existing tests were skipped, deleted or relaxed during this review.

| Run | Passed | Failed |
| --- | ---: | ---: |
| b84c933 | 174 | 69 |
| Submitted working tree | 182 | 69 |
| After corrections and two new cases | 184 | 69 |

Both changed scripts passed Node syntax checks. The Markdown Node suite passed 13/13. A separate mocked DOM smoke check covered persisted selection, switching, reload and assignment-list error display. No full browser or hosted Supabase test was performed.

### Classification of all 69 failures

All 69 predate this change by occurrence. Primary categories are mutually exclusive by immediate cause. **54 obsolete assumptions, 15 Supabase test-double dependencies, 0 new regressions, 0 other unexplained pre-existing failures.** No evidence requires a live Supabase outage to explain these failures.

- **Legacy** means a test expects local or signed-out access after the app moved to authenticated cloud data. Missing JSON fields reflect the error envelope or sign-in page. These failures stop before many downstream assertions.
- **Selection** is also obsolete. Three signed-in account tests assume an implicit programme. Previously the cloud operation failed with 502 or 503. Now selection is required first.
- **Fixture** means the sync fake implements only part of PostgREST. Fourteen completion setups and one quiz submission previously stopped at programme_not_found. Now the unsupported assignment lookup stops them with sync_unavailable. These are integration fixture dependencies.

The failing account and sync cases leave authentication, refresh and session recovery partly untested. Programme and outbox tests leave isolation and persistence partly untested. Quiz and frontend failures leave answer confidentiality, scoring, repeat submissions and history partly untested. A failure before those assertions cannot establish either a defect or a pass in those features. The assignment tests use mocks and do not close those gaps.

Numeric cells show observed versus expected HTTP status. Each test name belongs to the file immediately above it.


#### tests/test_account.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 1 | `test_credential_store_failure_fails_closed_and_has_no_plaintext_fallback` | Legacy | 401 vs 200 | 401 vs 200 |
| 2 | `test_csrf_protects_account_mutations_but_not_local_legacy_routes` | Legacy | 401 vs 200 | 401 vs 200 |
| 3 | `test_first_login_binds_database_and_refuses_other_cloud_user` | Selection | 502 vs 200 | 400 vs 200 |
| 4 | `test_invalid_credentials_and_offline_login_are_safe` | Legacy | 401 vs 200 | 401 vs 200 |
| 5 | `test_keyring_backend_unavailable_disables_login_before_network` | Legacy | 401 vs 200 | 401 vs 200 |
| 6 | `test_offline_restart_uses_cached_profile_and_recovers` | Selection | 503 vs 200 | 400 vs 200 |
| 7 | `test_refresh_invalid_grant_clears_session_but_local_api_works` | Legacy | 401 vs 200 | 401 vs 200 |
| 8 | `test_refresh_network_failure_keeps_token_and_recovers` | Selection | 503 vs 200 | 400 vs 200 |
| 9 | `test_repeated_401_stops_after_one_retry` | Legacy | 401 vs 200 | 401 vs 200 |
| 10 | `test_signed_out_without_config_or_with_bad_config_still_serves_local` | Legacy | 401 vs 200 | 401 vs 200 |

#### tests/test_api.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 11 | `test_activity_endpoint_returns_markdown_only_for_ready_weeks` | Legacy | 401 vs 200 | 401 vs 200 |
| 12 | `test_catch_up_lists_incomplete_ready_activities_before_today` | Legacy | Missing count | Missing count |
| 13 | `test_catch_up_requires_start_date` | Legacy | 401 vs 409 | 401 vs 409 |
| 14 | `test_complete_and_undo_reject_outline_and_unknown_activities` | Legacy | 401 vs 409 | 401 vs 409 |
| 15 | `test_complete_undo_reflects_in_progress_and_persists` | Legacy | 401 vs 200 | 401 vs 200 |
| 16 | `test_day_endpoint_returns_day_and_validates_range` | Legacy | 401 vs 200 | 401 vs 200 |
| 17 | `test_missing_content_returns_service_unavailable` | Legacy | 401 vs 503 | 401 vs 503 |
| 18 | `test_programme_endpoint_returns_overview` | Legacy | 401 vs 200 | 401 vs 200 |
| 19 | `test_project_endpoints_group_milestones_and_track_progress` | Legacy | 401 vs 200 | 401 vs 200 |
| 20 | `test_projects_endpoint_returns_empty_list_without_projects` | Legacy | 401 vs 200 | 401 vs 200 |
| 21 | `test_quiz_activity_exposes_no_answers_or_explanations` | Legacy | 401 vs 200 | 401 vs 200 |
| 22 | `test_start_date_endpoint_rejects_invalid_requests` | Legacy | Error vs start date | Error vs start date |
| 23 | `test_start_date_endpoints_get_set_and_update` | Legacy | Error vs start date | Error vs start date |
| 24 | `test_today_defaults_to_local_date_and_rejects_bad_date` | Legacy | 401 vs 200 | 401 vs 200 |
| 25 | `test_today_requires_start_date` | Legacy | 401 vs 409 | 401 vs 409 |
| 26 | `test_today_schedule_for_boundary_and_scheduled_dates` | Legacy | Missing status | Missing status |
| 27 | `test_week_endpoint_rejects_unknown_week[0]` | Legacy | 401 vs 404 | 401 vs 404 |
| 28 | `test_week_endpoint_rejects_unknown_week[13]` | Legacy | 401 vs 404 | 401 vs 404 |
| 29 | `test_week_endpoint_returns_days_and_outline_availability` | Legacy | 401 vs 200 | 401 vs 200 |

#### tests/test_frontend.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 30 | `test_activity_completion_and_undo_update_progress` | Legacy | 401 vs 200 | 401 vs 200 |
| 31 | `test_dashboard_loading_data_flow` | Legacy | Missing start_date | Missing start_date |
| 32 | `test_markdown_rendering_content_and_node_suite` | Legacy | Missing available | Missing available |
| 33 | `test_page_shells_and_static_assets_are_served` | Legacy | Sign-in page | Sign-in page |
| 34 | `test_page_shells_escape_dynamic_route_values` | Legacy | Sign-in page | Sign-in page |
| 35 | `test_progress_page_aggregates_real_api_updates` | Legacy | 401 vs 200 | 401 vs 200 |
| 36 | `test_quiz_retrieval_submission_confidentiality_and_history` | Legacy | 401 vs 200 | 401 vs 200 |
| 37 | `test_start_date_changes_update_schedule_without_resetting_progress` | Legacy | Error vs start date | Error vs start date |
| 38 | `test_week_day_activity_navigation_and_outline_restrictions` | Legacy | Missing status | Missing status |

#### tests/test_migrations.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 39 | `test_migrated_database_keeps_legacy_api_behaviour` | Legacy | Missing id | Missing id |

#### tests/test_outbox.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 40 | `test_programme_isolation_and_internal_api` | Legacy | Missing programmes | Missing programmes |
| 41 | `test_reads_and_settings_do_not_generate_events` | Legacy | 401 vs 200 | 401 vs 200 |

#### tests/test_programmes.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 42 | `test_quiz_attempts_are_scoped_per_programme_with_internal_attempt_ref` | Legacy | 401 vs 201 | 401 vs 201 |
| 43 | `test_second_programme_is_registered_and_isolated_from_legacy_data` | Legacy | Missing count | Missing count |

#### tests/test_question_bank.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 44 | `test_question_bank_api_lists_and_filters_576_records` | Legacy | 401 vs 200 | 401 vs 200 |
| 45 | `test_question_bank_import_does_not_affect_programmes_or_api` | Legacy | 401 vs 200 | 401 vs 200 |

#### tests/test_quiz_api.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 46 | `test_failing_submission_scores_without_partial_credit_and_still_completes` | Legacy | 401 vs 201 | 401 vs 201 |
| 47 | `test_idempotency_keys_prevent_duplicate_attempts_and_conflicts` | Legacy | 401 vs 201 | 401 vs 201 |
| 48 | `test_malformed_and_invalid_submissions_are_rejected_without_side_effects` | Legacy | 401 vs 400 | 401 vs 400 |
| 49 | `test_manual_quiz_completion_is_rejected_but_other_activities_still_work` | Legacy | 401 vs 409 | 401 vs 409 |
| 50 | `test_multiple_attempts_persist_and_historical_attempt_remains_immutable` | Legacy | 401 vs 201 | 401 vs 201 |
| 51 | `test_partial_answers_are_allowed_and_unanswered_questions_score_zero` | Legacy | 401 vs 201 | 401 vs 201 |
| 52 | `test_passing_submission_scores_persists_and_completes_activity` | Legacy | Missing completed | Missing completed |
| 53 | `test_quiz_retrieval_is_safe_and_limited_to_ready_weeks` | Legacy | 401 vs 200 | 401 vs 200 |

#### tests/test_sync.py

| # | Test | Class | Baseline | Submitted and final |
| ---: | --- | --- | --- | --- |
| 54 | `test_background_worker_startup_and_event_wake_syncs_automatically` | Fixture | 404 vs 200 | 502 vs 200 |
| 55 | `test_concurrent_local_writes_during_network_sync_are_not_blocked_or_lost` | Fixture | 404 vs 200 | 502 vs 200 |
| 56 | `test_duplicate_delivery_and_stale_lease_resend_same_event_id` | Fixture | 404 vs 200 | 502 vs 200 |
| 57 | `test_expired_access_token_refreshes_once_and_reauth_after_second_401` | Fixture | 404 vs 200 | 502 vs 200 |
| 58 | `test_ingest_status_mapping_and_http_400_isolation` | Fixture | 404 vs 200 | 502 vs 200 |
| 59 | `test_invalid_refresh_grant_preserves_queue_and_requires_sign_in` | Fixture | 404 vs 200 | 502 vs 200 |
| 60 | `test_logout_preserves_pending_events_and_relogin_syncs` | Fixture | 404 vs 200 | 502 vs 200 |
| 61 | `test_offline_then_online_retries_with_backoff_and_clears_status` | Fixture | 404 vs 200 | 502 vs 200 |
| 62 | `test_private_programme_excluded_until_locally_shared_again` | Fixture | 404 vs 200 | 502 vs 200 |
| 63 | `test_quiz_upload_contains_only_allowlisted_summary_no_private_content` | Fixture | 404 vs 201 | 502 vs 201 |
| 64 | `test_restart_rehydrates_vault_and_syncs_preserved_pending_events` | Fixture | 404 vs 200 | 502 vs 200 |
| 65 | `test_retry_after_header_is_honoured_for_429_and_5xx` | Fixture | 404 vs 200 | 502 vs 200 |
| 66 | `test_revoked_connection_and_partial_consent_block_without_uploading` | Fixture | 404 vs 200 | 502 vs 200 |
| 67 | `test_server_visibility_rejection_and_not_shared_response_keep_events_blocked` | Fixture | 404 vs 200 | 502 vs 200 |
| 68 | `test_sync_status_manual_endpoint_csrf_and_default_disabled` | Legacy | 401 vs 200 | 401 vs 200 |
| 69 | `test_two_user_isolation_and_account_mismatch_preserve_pending` | Fixture | 404 vs 200 | 502 vs 200 |
