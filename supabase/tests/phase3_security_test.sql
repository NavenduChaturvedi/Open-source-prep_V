-- Phase 3 cloud schema security verification.
-- Run with psql against a database where the Phase 3 migration is applied.
-- This file is self-contained inside one transaction and rolls back all data.
--
-- It uses two separate auth users and exercises RLS, mutual consent, sharing,
-- revocation, idempotency, ownership-forging attempts and function grants.

\set ON_ERROR_STOP on

begin;

create schema test_helpers;
grant usage on schema test_helpers to public;

create function test_helpers.assert_true(p_condition boolean, p_label text)
returns void
language plpgsql
as $$
begin
    if p_condition is distinct from true then
        raise exception 'ASSERT FAILED: %', p_label;
    end if;
end;
$$;

create function test_helpers.expect_sqlstate(
    p_sql text,
    p_expected text,
    p_label text
)
returns void
language plpgsql
as $$
declare
    v_actual text;
begin
    begin
        execute p_sql;
    exception when others then
        v_actual := sqlstate;
    end;
    if v_actual is distinct from p_expected then
        raise exception 'ASSERT FAILED: % (expected sqlstate %, got %)',
            p_label, p_expected, coalesce(v_actual, '<success>');
    end if;
end;
$$;

grant execute on all functions in schema test_helpers to public;

-- Fixed test identities (valid UUIDs; version bits are not security relevant).
-- User A: 11111111-1111-7111-8111-111111111111
-- User B: 22222222-2222-7222-8222-222222222222
-- Missing user C: 33333333-3333-7333-8333-333333333333

insert into auth.users (id, email)
values
    ('11111111-1111-7111-8111-111111111111', 'phase3-user-a@example.test'),
    ('22222222-2222-7222-8222-222222222222', 'phase3-user-b@example.test');

-- ---------------------------------------------------------------------------
-- Profiles: own-row access, validation, no cross-user access or ownership forgery
-- ---------------------------------------------------------------------------

set local role authenticated;

select test_helpers.expect_sqlstate(
    $$select public.request_connection('22222222-2222-7222-8222-222222222222'::uuid)$$,
    '28000',
    'authenticated role without a user claim is rejected'
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

insert into public.profiles (user_id, display_name, timezone, daily_goal_minutes)
values (
    '11111111-1111-7111-8111-111111111111',
    '  Alice  ',
    'Asia/Kolkata',
    60
);

select test_helpers.assert_true(
    (
        select count(*) = 1 and min(display_name) = 'Alice'
        from public.profiles
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'A can create and read own trimmed profile'
);

select test_helpers.expect_sqlstate(
    $$update public.profiles set timezone = 'Mars/Olympus'$$,
    '22023',
    'invalid timezone is rejected'
);

select test_helpers.expect_sqlstate(
    $$insert into public.profiles (user_id, display_name)
       values ('22222222-2222-7222-8222-222222222222', 'Bobby')$$,
    '42501',
    'A cannot create a profile for B'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';

insert into public.profiles (user_id, display_name)
values ('22222222-2222-7222-8222-222222222222', 'Bob');

select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.profiles
        where user_id = '22222222-2222-7222-8222-222222222222'
    ),
    'B reads own profile'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.profiles
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'B cannot read A private profile'
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.profiles
        where user_id = '22222222-2222-7222-8222-222222222222'
    ),
    'A cannot read B private profile'
);

update public.profiles
set display_name = 'Hacked by A'
where user_id = '22222222-2222-7222-8222-222222222222';
select test_helpers.expect_sqlstate(
    $$update public.profiles
      set user_id = '22222222-2222-7222-8222-222222222222'
      where user_id = '11111111-1111-7111-8111-111111111111'$$,
    '42501',
    'A cannot reassign profile ownership'
);
set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select test_helpers.assert_true(
    (
        select count(*) = 1 and bool_and(display_name = 'Bob')
        from public.profiles
        where user_id = '22222222-2222-7222-8222-222222222222'
    ),
    'A cannot modify B profile through RLS'
);
set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

-- ---------------------------------------------------------------------------
-- Programmes: owner-only writes, no forged owner_id, shared metadata only
-- ---------------------------------------------------------------------------

insert into public.programmes (id, owner_id, client_key, title, total_days, total_activities)
values
    (
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa',
        '11111111-1111-7111-8111-111111111111',
        'a-shared', 'A Shared Programme', 10, 20
    ),
    (
        'aaaaaaaa-0000-7000-8000-000000000002',
        '11111111-1111-7111-8111-111111111111',
        'a-private', 'A Private Programme', 10, 20
    );

select test_helpers.expect_sqlstate(
    format(
        $$insert into public.programmes (id, owner_id, client_key, title)
           values ('aaaaaaaa-0000-7000-8000-000000000003', %L, 'forged', 'Forged')$$,
        '22222222-2222-7222-8222-222222222222'
    ),
    '42501',
    'A cannot create a programme owned by B'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
insert into public.programmes (id, owner_id, client_key, title, total_days, total_activities)
values (
    'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb',
    '22222222-2222-7222-8222-222222222222',
    'b-programme', 'B Programme', 5, 10
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select test_helpers.assert_true(
    (select count(*) = 0 from public.programmes where owner_id = '22222222-2222-7222-8222-222222222222'),
    'A cannot read B private programme'
);
update public.programmes
set title = 'Stolen by A'
where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb';
delete from public.programmes
where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb';

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select test_helpers.assert_true(
    (
        select count(*) = 1 and min(title) = 'B Programme'
        from public.programmes
        where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
    ),
    'A cannot update or delete B programme through RLS'
);

update public.programmes
set total_activities = 11
where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb';
select test_helpers.assert_true(
    (
        select count(*) = 1 and bool_and(total_activities = 11)
        from public.programmes
        where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
    ),
    'owner can update allowed columns of own programme'
);

-- ---------------------------------------------------------------------------
-- Connections: explicit request, only recipient can accept, direct writes denied
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

select test_helpers.expect_sqlstate(
    $$select public.request_connection('11111111-1111-7111-8111-111111111111'::uuid)$$,
    '22023',
    'self connection request is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.request_connection('33333333-3333-7333-8333-333333333333'::uuid)$$,
    'P0002',
    'connection request to missing user is rejected'
);
select test_helpers.expect_sqlstate(
    $$insert into public.learning_connections (user_a, user_b, requested_by)
       values (
           '11111111-1111-7111-8111-111111111111',
           '22222222-2222-7222-8222-222222222222',
           '11111111-1111-7111-8111-111111111111'
       )$$,
    '42501',
    'direct connection insert is denied'
);

select public.request_connection('22222222-2222-7222-8222-222222222222'::uuid) as connection_ab \gset

select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(user_a = '11111111-1111-7111-8111-111111111111'::uuid)
            and bool_and(user_b = '22222222-2222-7222-8222-222222222222'::uuid)
            and bool_and(requested_by = '11111111-1111-7111-8111-111111111111'::uuid)
            and bool_and(user_a_consented_at is not null)
            and bool_and(user_b_consented_at is null)
            and bool_and(revoked_at is null)
        from public.learning_connections
        where id = :'connection_ab'::uuid
    ),
    'pending connection records only requester consent'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.learning_connections
        where (user_a = '11111111-1111-7111-8111-111111111111'::uuid
               and user_b = '22222222-2222-7222-8222-222222222222'::uuid
               and requested_by = '22222222-2222-7222-8222-222222222222'::uuid)
    ),
    'other user consent was not fabricated'
);

select test_helpers.expect_sqlstate(
    format(
        'select public.respond_connection(%L::uuid, true)',
        :'connection_ab'
    ),
    '42501',
    'requester cannot accept their own request'
);
select test_helpers.expect_sqlstate(
    format(
        'update public.learning_connections set user_b_consented_at = now() where id = %L::uuid',
        :'connection_ab'
    ),
    '42501',
    'direct consent update is denied'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.set_programme_visibility(%L::uuid, %L::uuid, true)',
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa',
        :'connection_ab'
    ),
    'P0001',
    'cannot share programme before connection is accepted'
);

-- Pending connection must not allow sharing or ingestion.
select test_helpers.assert_true(
    public.ingest_activity_events(
        jsonb_build_array(
            jsonb_build_object(
                'id', 'a1111111-1111-7111-8111-111111111111',
                'programme_id', 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa',
                'event_type', 'activity_completed',
                'activity_ref', 'w01-d01.exercise',
                'activity_type', 'exercise',
                'revision', 1,
                'estimated_minutes', 30,
                'occurred_at', '2026-12-24T10:00:00Z',
                'summary', jsonb_build_object(
                    'title', 'Exercise 1', 'week', 1, 'day', 1
                )
            )
        )
    ) = '[{"id":"a1111111-1111-7111-8111-111111111111","status":"not_shared"}]'::jsonb,
    'pending connection blocks ingestion'
);
select test_helpers.assert_true(
    (select count(*) = 0 from public.activity_events),
    'no event stored while pending'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';

select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.learning_connections
        where id = :'connection_ab'::uuid
    ),
    'recipient can see the incoming connection request'
);
select public.respond_connection(:'connection_ab'::uuid, true);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(user_a_consented_at is not null)
            and bool_and(user_b_consented_at is not null)
            and bool_and(revoked_at is null)
        from public.learning_connections
        where id = :'connection_ab'::uuid
    ),
    'recipient acceptance creates mutual consent'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.respond_connection(%L::uuid, true)',
        :'connection_ab'
    ),
    'P0001',
    'connection cannot be accepted twice'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.set_programme_visibility(%L::uuid, %L::uuid, true)',
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa',
        :'connection_ab'
    ),
    'P0002',
    'non-owner cannot change another user programme visibility'
);

-- Accepted but not yet shared: B still sees no A programme or activity.
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programmes
        where id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
    ),
    'accepted connection alone does not expose unshared programme'
);
select test_helpers.assert_true(
    (select count(*) = 0 from public.activity_events),
    'accepted connection alone does not expose unshared events'
);

-- ---------------------------------------------------------------------------
-- Sharing enabled in A -> B direction; events are strict allowlisted summaries
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

select public.set_programme_visibility(
    'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'::uuid,
    :'connection_ab'::uuid,
    true
);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(shared)
            and bool_and(updated_by = '11111111-1111-7111-8111-111111111111'::uuid)
        from public.programme_visibility
        where programme_id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
          and connection_id = :'connection_ab'::uuid
    ),
    'owner can share own programme for the accepted connection'
);

select public.ingest_activity_events(
    $json$[
      {
        "id": "a1111111-1111-7111-8111-111111111111",
        "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
        "event_type": "activity_completed",
        "activity_ref": "w01-d01.exercise",
        "activity_type": "exercise",
        "revision": 1,
        "estimated_minutes": 30,
        "occurred_at": "2026-12-24T10:00:00Z",
        "summary": {"title": "Exercise 1", "week": 1, "day": 1}
      }
    ]$json$::jsonb
) as first_ingest \gset

select test_helpers.assert_true(
    :'first_ingest'::jsonb = '[{"id":"a1111111-1111-7111-8111-111111111111","status":"accepted"}]'::jsonb,
    'valid activity event is accepted'
);

-- Same event ID resubmitted with altered data must not create or mutate a row.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a1111111-1111-7111-8111-111111111111",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 99,
            "estimated_minutes": 999,
            "occurred_at": "2026-12-24T11:00:00Z",
            "summary": {"title": "Tampered", "week": 2, "day": 2}
          }
        ]$json$::jsonb
    ) = '[{"id":"a1111111-1111-7111-8111-111111111111","status":"duplicate"}]'::jsonb,
    'duplicate event ID is idempotent'
);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and min(revision) = 1
            and min(summary->>'title') = 'Exercise 1'
        from public.activity_events
        where id = 'a1111111-1111-7111-8111-111111111111'::uuid
    ),
    'duplicate event did not overwrite original row'
);

-- Quiz summary with stable attempt reference, no answers/snapshots allowed.
select public.ingest_activity_events(
    $json$[
      {
        "id": "a2222222-2222-7222-8222-222222222222",
        "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
        "event_type": "quiz_attempt_recorded",
        "activity_ref": "w01-d01.quiz",
        "activity_type": "quiz",
        "revision": 2,
        "estimated_minutes": 0,
        "occurred_at": "2026-12-24T10:05:00Z",
        "attempt_ref": "c1111111-1111-7111-8111-111111111111",
        "summary": {
          "title": "Quiz 1",
          "week": 1,
          "day": 1,
          "quiz_id": "quiz-w01",
          "attempt_ref": "c1111111-1111-7111-8111-111111111111",
          "score": 6,
          "max_score": 6,
          "passed": true,
          "percentage": 100.0,
          "content_version": "sha256:test",
          "scoring_version": 1
        }
      }
    ]$json$::jsonb
) = '[{"id":"a2222222-2222-7222-8222-222222222222","status":"accepted"}]'::jsonb
;

select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a2222222-2222-7222-8222-222222222222",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "quiz_attempt_recorded",
            "activity_ref": "w01-d01.quiz",
            "activity_type": "quiz",
            "revision": 2,
            "estimated_minutes": 0,
            "occurred_at": "2026-12-24T10:05:00Z",
            "attempt_ref": "c1111111-1111-7111-8111-111111111111",
            "summary": {
              "title": "Quiz 1",
              "week": 1,
              "day": 1,
              "quiz_id": "quiz-w01",
              "attempt_ref": "c1111111-1111-7111-8111-111111111111",
              "score": 6,
              "max_score": 6,
              "passed": true,
              "percentage": 100.0,
              "content_version": "sha256:test",
              "scoring_version": 1
            }
          }
        ]$json$::jsonb
    ) = '[{"id":"a2222222-2222-7222-8222-222222222222","status":"duplicate"}]'::jsonb,
    'duplicate quiz event ID is idempotent'
);

-- Same quiz attempt reference with a fresh event ID is also deduplicated.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a2222222-2222-7222-8222-222222222223",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "quiz_attempt_recorded",
            "activity_ref": "w01-d01.quiz",
            "activity_type": "quiz",
            "revision": 2,
            "estimated_minutes": 0,
            "occurred_at": "2026-12-24T10:05:00Z",
            "attempt_ref": "c1111111-1111-7111-8111-111111111111",
            "summary": {
              "title": "Quiz 1",
              "week": 1,
              "day": 1,
              "quiz_id": "quiz-w01",
              "attempt_ref": "c1111111-1111-7111-8111-111111111111",
              "score": 6,
              "max_score": 6,
              "passed": true,
              "percentage": 100.0,
              "content_version": "sha256:test",
              "scoring_version": 1
            }
          }
        ]$json$::jsonb
    ) = '[{"id":"a2222222-2222-7222-8222-222222222223","status":"duplicate"}]'::jsonb,
    'duplicate quiz attempt reference is idempotent'
);

-- Invalid/sensitive fields must be rejected by the allowlist.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a2222222-2222-7222-8222-222222222224",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 3,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:10:00Z",
            "summary": {
              "title": "Exercise 1",
              "week": 1,
              "day": 1,
              "notes": "private notes must not be stored"
            }
          },
          {
            "id": "a2222222-2222-7222-8222-222222222225",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "quiz_attempt_recorded",
            "activity_ref": "w01-d01.quiz",
            "activity_type": "quiz",
            "revision": 3,
            "estimated_minutes": 0,
            "occurred_at": "2026-12-24T10:10:00Z",
            "attempt_ref": "c1111111-1111-7111-8111-111111111112",
            "summary": {
              "title": "Quiz 1",
              "week": 1,
              "day": 1,
              "quiz_id": "quiz-w01",
              "attempt_ref": "c1111111-1111-7111-8111-111111111112",
              "score": 6,
              "max_score": 6,
              "passed": true,
              "percentage": 100.0,
              "content_version": "sha256:test",
              "scoring_version": 1,
              "answers": {"q1": "secret answer"}
            }
          },
          {
            "id": "a2222222-2222-7222-8222-222222222226",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 3,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:10:00Z",
            "user_id": "22222222-2222-7222-8222-222222222222",
            "summary": {"title": "Exercise 1", "week": 1, "day": 1}
          }
        ]$json$::jsonb
    ) = '[
      {"id":"a2222222-2222-7222-8222-222222222224","status":"invalid"},
      {"id":"a2222222-2222-7222-8222-222222222225","status":"invalid"},
      {"id":"a2222222-2222-7222-8222-222222222226","status":"invalid"}
    ]'::jsonb,
    'notes, quiz answers and client-supplied user_id are rejected'
);
select test_helpers.assert_true(
    (select count(*) = 2 from public.activity_events),
    'invalid/leaky payloads did not create rows'
);

-- Event for another user's private programme cannot be ingested/forged.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a3333333-3333-7333-8333-333333333333",
            "programme_id": "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 1,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:15:00Z",
            "summary": {"title": "Forged", "week": 1, "day": 1}
          }
        ]$json$::jsonb
    ) = '[{"id":"a3333333-3333-7333-8333-333333333333","status":"not_owner"}]'::jsonb,
    'A cannot ingest an event into B programme'
);

-- Private second programme of A is not share-enabled and cannot be ingested.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a3333333-3333-7333-8333-333333333334",
            "programme_id": "aaaaaaaa-0000-7000-8000-000000000002",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 1,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:15:00Z",
            "summary": {"title": "Private", "week": 1, "day": 1}
          }
        ]$json$::jsonb
    ) = '[{"id":"a3333333-3333-7333-8333-333333333334","status":"not_shared"}]'::jsonb,
    'unshared A programme blocks ingestion of queued events'
);

-- ---------------------------------------------------------------------------
-- B can read A shared activity, not A private programme
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';

select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.programmes
        where id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
    ),
    'B sees shared A programme metadata'
);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(shared)
        from public.programme_visibility
        where programme_id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
          and connection_id = :'connection_ab'::uuid
    ),
    'B sees A visibility row only while it is shared and connected'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programmes
        where id = 'aaaaaaaa-0000-7000-8000-000000000002'
    ),
    'B cannot see A unshared second programme'
);
select test_helpers.assert_true(
    (
        select count(*) = 2
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'B sees only A events for the shared programme'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.activity_events
        where programme_id = 'aaaaaaaa-0000-7000-8000-000000000002'
    ),
    'B sees no events for A private programme'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.profiles
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'B still cannot read A private profile'
);

-- ---------------------------------------------------------------------------
-- Direction B -> A, then revoke B share and verify both directions independently
-- ---------------------------------------------------------------------------

select public.set_programme_visibility(
    'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'::uuid,
    :'connection_ab'::uuid,
    true
);
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "b1111111-1111-7111-8111-111111111111",
            "programme_id": "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb",
            "event_type": "activity_undone",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 2,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:20:00Z",
            "summary": {"title": "B Exercise", "week": 1, "day": 1}
          }
        ]$json$::jsonb
    ) = '[{"id":"b1111111-1111-7111-8111-111111111111","status":"accepted"}]'::jsonb,
    'B can ingest event when B shares its own programme'
);

-- Reusing another user's event ID must not overwrite or reveal that row.
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a1111111-1111-7111-8111-111111111111",
            "programme_id": "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb",
            "event_type": "activity_completed",
            "activity_ref": "w01-d01.exercise",
            "activity_type": "exercise",
            "revision": 7,
            "estimated_minutes": 5,
            "occurred_at": "2026-12-24T10:21:00Z",
            "summary": {"title": "Collision", "week": 9, "day": 9}
          }
        ]$json$::jsonb
    ) = '[{"id":"a1111111-1111-7111-8111-111111111111","status":"conflict"}]'::jsonb,
    'another user cannot reuse an existing event ID'
);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(user_id = '11111111-1111-7111-8111-111111111111'::uuid)
            and bool_and(revision = 1)
            and bool_and(summary->>'title' = 'Exercise 1')
        from public.activity_events
        where id = 'a1111111-1111-7111-8111-111111111111'::uuid
    ),
    'foreign event ID collision leaves the original row unchanged'
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.activity_events
        where user_id = '22222222-2222-7222-8222-222222222222'
          and id = 'b1111111-1111-7111-8111-111111111111'
    ),
    'A sees B event when B shares'
);
select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.programmes
        where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
    ),
    'A sees B shared programme metadata'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select public.set_programme_visibility(
    'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'::uuid,
    :'connection_ab'::uuid,
    false
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.activity_events
        where user_id = '22222222-2222-7222-8222-222222222222'
    ),
    'revoking B share removes A access to B activity'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programmes
        where id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
    ),
    'revoking B share removes A access to B programme metadata'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programme_visibility
        where programme_id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
          and connection_id = :'connection_ab'::uuid
    ),
    'revoking B share hides B visibility row from A'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select test_helpers.assert_true(
    (
        select count(*) = 1
        from public.activity_events
        where user_id = '22222222-2222-7222-8222-222222222222'
    ),
    'B still sees own event after unsharing'
);
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "b2222222-2222-7222-8222-222222222222",
            "programme_id": "bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb",
            "event_type": "activity_completed",
            "activity_ref": "w01-d02.exercise",
            "activity_type": "exercise",
            "revision": 3,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:25:00Z",
            "summary": {"title": "B Queued", "week": 1, "day": 2}
          }
        ]$json$::jsonb
    ) = '[{"id":"b2222222-2222-7222-8222-222222222222","status":"not_shared"}]'::jsonb,
    'revoked B share blocks ingestion of queued events'
);

-- A still shares its programme, so B continues to see A activity.
select test_helpers.assert_true(
    (
        select count(*) = 2
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'B still sees A shared activity while A share remains enabled'
);

-- ---------------------------------------------------------------------------
-- Revoke A share: stops access and ingestion while preserving A own history
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select public.set_programme_visibility(
    'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'::uuid,
    :'connection_ab'::uuid,
    false
);
select test_helpers.assert_true(
    (
        select count(*) = 2
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'owner retains own event history after unsharing'
);
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a4444444-4444-7444-8444-444444444444",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "activity_completed",
            "activity_ref": "w01-d02.exercise",
            "activity_type": "exercise",
            "revision": 4,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:30:00Z",
            "summary": {"title": "Queued", "week": 1, "day": 2}
          }
        ]$json$::jsonb
    ) = '[{"id":"a4444444-4444-7444-8444-444444444444","status":"not_shared"}]'::jsonb,
    'revoked A share blocks ingestion of queued events'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'revoking A share removes B access to A activity'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programmes
        where id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
    ),
    'revoking A share removes B access to A programme metadata'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programme_visibility
        where programme_id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
          and connection_id = :'connection_ab'::uuid
    ),
    'revoking A share hides A visibility row from B'
);

-- ---------------------------------------------------------------------------
-- Connection revocation blocks access and ingestion even with stale visibility
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select public.set_programme_visibility(
    'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'::uuid,
    :'connection_ab'::uuid,
    true
);
select test_helpers.assert_true(
    (
        select count(*) = 2
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    're-sharing restores owner access state'
);

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select test_helpers.assert_true(
    (
        select count(*) = 2
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    're-sharing restores partner read access'
);
select public.revoke_connection(:'connection_ab'::uuid);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(revoked_at is not null)
            and bool_and(revoked_by = '22222222-2222-7222-8222-222222222222'::uuid)
        from public.learning_connections
        where id = :'connection_ab'::uuid
    ),
    'either member can revoke an accepted connection'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.activity_events
        where user_id = '11111111-1111-7111-8111-111111111111'
    ),
    'revoked connection blocks partner read even if visibility flag remains true'
);
select test_helpers.assert_true(
    (
        select count(*) = 0
        from public.programme_visibility
        where programme_id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa'
          and connection_id = :'connection_ab'::uuid
    ),
    'revoked connection hides shared visibility row from partner'
);

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';
select test_helpers.assert_true(
    public.ingest_activity_events(
        $json$[
          {
            "id": "a4444444-4444-7444-8444-444444444446",
            "programme_id": "aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa",
            "event_type": "activity_completed",
            "activity_ref": "w01-d03.exercise",
            "activity_type": "exercise",
            "revision": 5,
            "estimated_minutes": 30,
            "occurred_at": "2026-12-24T10:35:00Z",
            "summary": {"title": "Queued after revoke", "week": 1, "day": 3}
          }
        ]$json$::jsonb
    ) = '[{"id":"a4444444-4444-7444-8444-444444444446","status":"not_shared"}]'::jsonb,
    'revoked connection blocks ingestion of queued events'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.set_programme_visibility(%L::uuid, %L::uuid, true)',
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaaaaaa',
        :'connection_ab'
    ),
    'P0001',
    'visibility cannot be set on a revoked connection'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.respond_connection(%L::uuid, true)',
        :'connection_ab'
    ),
    'P0001',
    'revoked connection cannot be accepted'
);

-- New request after revocation is a fresh pending connection; decline works.
select public.request_connection('22222222-2222-7222-8222-222222222222'::uuid) as connection_ab2 \gset
select test_helpers.assert_true(
    :'connection_ab2'::uuid <> :'connection_ab'::uuid,
    'a new request after revocation gets a new connection row'
);
select test_helpers.expect_sqlstate(
    format(
        'select public.respond_connection(%L::uuid, true)',
        :'connection_ab2'
    ),
    '42501',
    'requester still cannot accept own new request'
);
set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';
select public.respond_connection(:'connection_ab2'::uuid, false);
select test_helpers.assert_true(
    (
        select count(*) = 1
            and bool_and(revoked_at is not null)
            and bool_and(revoked_by = '22222222-2222-7222-8222-222222222222'::uuid)
            and bool_and(user_b_consented_at is null)
        from public.learning_connections
        where id = :'connection_ab2'::uuid
    ),
    'recipient can decline a pending request without consenting'
);

-- ---------------------------------------------------------------------------
-- Anonymous role has no table or RPC privileges
-- ---------------------------------------------------------------------------

reset role;
set local role anon;

select test_helpers.expect_sqlstate(
    'select * from public.profiles',
    '42501',
    'anon cannot read profiles'
);
select test_helpers.expect_sqlstate(
    'select * from public.learning_connections',
    '42501',
    'anon cannot read connections'
);
select test_helpers.expect_sqlstate(
    'select * from public.programmes',
    '42501',
    'anon cannot read programmes'
);
select test_helpers.expect_sqlstate(
    'select * from public.programme_visibility',
    '42501',
    'anon cannot read visibility'
);
select test_helpers.expect_sqlstate(
    'select * from public.activity_events',
    '42501',
    'anon cannot read activity events'
);
select test_helpers.expect_sqlstate(
    $$select public.request_connection('22222222-2222-7222-8222-222222222222'::uuid)$$,
    '42501',
    'anon cannot execute connection RPC'
);
select test_helpers.expect_sqlstate(
    $$select public.ingest_activity_events('[]'::jsonb)$$,
    '42501',
    'anon cannot execute ingest RPC'
);

-- ---------------------------------------------------------------------------
-- Structural security assertions
-- ---------------------------------------------------------------------------

reset role;

select test_helpers.assert_true(
    (
        select count(*) = 5
        from pg_catalog.pg_class c
        join pg_catalog.pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'public'
          and c.relname in (
              'profiles', 'learning_connections', 'programmes',
              'programme_visibility', 'activity_events'
          )
          and c.relrowsecurity
    ),
    'RLS is enabled on all five exposed tables'
);

select test_helpers.assert_true(
    (
        select count(distinct c.relname) = 5
        from pg_catalog.pg_policy p
        join pg_catalog.pg_class c on c.oid = p.polrelid
        join pg_catalog.pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'public'
          and c.relname in (
              'profiles', 'learning_connections', 'programmes',
              'programme_visibility', 'activity_events'
          )
    ),
    'every exposed table has an explicit RLS policy'
);

select test_helpers.assert_true(
    (
        select count(*) = 5
            and bool_and(p.prosecdef)
            and bool_and(
                exists (
                    select 1
                    from unnest(coalesce(p.proconfig, array[]::text[])) cfg
                    where cfg like 'search_path=%'
                )
            )
        from pg_catalog.pg_proc p
        join pg_catalog.pg_namespace n on n.oid = p.pronamespace
        where n.nspname = 'private'
          and p.proname in (
              'request_connection',
              'respond_connection',
              'revoke_connection',
              'set_programme_visibility',
              'ingest_activity_events'
          )
    ),
    'private RPC implementations are SECURITY DEFINER with pinned search_path'
);

select test_helpers.assert_true(
    (
        select count(*) = 5
            and bool_and(not p.prosecdef)
            and bool_and(
                exists (
                    select 1
                    from unnest(coalesce(p.proconfig, array[]::text[])) cfg
                    where cfg like 'search_path=%'
                )
            )
        from pg_catalog.pg_proc p
        join pg_catalog.pg_namespace n on n.oid = p.pronamespace
        where n.nspname = 'public'
          and p.proname in (
              'request_connection',
              'respond_connection',
              'revoke_connection',
              'set_programme_visibility',
              'ingest_activity_events'
          )
    ),
    'public RPC wrappers are SECURITY INVOKER with pinned search_path'
);

select test_helpers.assert_true(
    not has_table_privilege('anon', 'public.profiles', 'select,insert,update,delete')
    and not has_table_privilege('anon', 'public.learning_connections', 'select,insert,update,delete')
    and not has_table_privilege('anon', 'public.programmes', 'select,insert,update,delete')
    and not has_table_privilege('anon', 'public.programme_visibility', 'select,insert,update,delete')
    and not has_table_privilege('anon', 'public.activity_events', 'select,insert,update,delete'),
    'anon has no table privileges on exposed tables'
);

select test_helpers.assert_true(
    not has_table_privilege('authenticated', 'public.learning_connections', 'insert,update,delete')
    and not has_table_privilege('authenticated', 'public.programme_visibility', 'insert,update,delete')
    and not has_table_privilege('authenticated', 'public.activity_events', 'insert,update,delete'),
    'authenticated cannot directly mutate connections, visibility or events'
);

select test_helpers.assert_true(
    not has_function_privilege('anon', 'public.request_connection(uuid)', 'execute')
    and not has_function_privilege('anon', 'public.respond_connection(uuid,boolean)', 'execute')
    and not has_function_privilege('anon', 'public.revoke_connection(uuid)', 'execute')
    and not has_function_privilege('anon', 'public.set_programme_visibility(uuid,uuid,boolean)', 'execute')
    and not has_function_privilege('anon', 'public.ingest_activity_events(jsonb)', 'execute'),
    'anon cannot execute public RPC wrappers'
);

select test_helpers.assert_true(
    has_function_privilege('authenticated', 'public.ingest_activity_events(jsonb)', 'execute')
    and not has_function_privilege('authenticated', 'private.is_uuid(text)', 'execute')
    and not has_function_privilege('authenticated', 'private.is_nonnegative_integer(jsonb)', 'execute')
    and not has_function_privilege('authenticated', 'private.is_positive_integer(jsonb)', 'execute')
    and not has_function_privilege('authenticated', 'private.is_valid_event_summary(text,jsonb,uuid)', 'execute')
    and not has_function_privilege('authenticated', 'private.profiles_before_write()', 'execute')
    and not has_function_privilege('authenticated', 'private.touch_updated_at()', 'execute'),
    'authenticated can call RPCs but not internal validation or trigger helpers'
);

-- The two distinct users still exist only inside this rolled-back test.
select test_helpers.assert_true(
    (
        select count(distinct user_id) = 2
        from public.profiles
    ),
    'two separate test users were exercised'
);

rollback;

\echo 'Phase 3 security verification passed.'
