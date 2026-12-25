-- Phase 4 device registration migration security verification.
-- Run with psql against a database where the Phase 3 and Phase 4 migrations
-- are applied.  This file is self-contained inside one transaction and rolls
-- back all data.
--
-- It uses two separate auth users and exercises device RPC ownership, the
-- single-primary rule, validation, revocation and explicit grants.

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

insert into auth.users (id, email)
values
    ('11111111-1111-7111-8111-111111111111', 'phase4-user-a@example.test'),
    ('22222222-2222-7222-8222-222222222222', 'phase4-user-b@example.test');

-- Device IDs for A: aaaaaaaa-...-0001 through 0004; B: bbbbbbbb-...-0001.
-- ---------------------------------------------------------------------------
-- Anonymous and no-user-claim callers cannot register devices
-- ---------------------------------------------------------------------------

set local role anon;

select test_helpers.expect_sqlstate(
    $$select * from public.devices$$,
    '42501',
    'anon cannot select devices'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
        'Laptop',
        'windows'
    )$$,
    '42501',
    'anon cannot execute register_device'
);

set local role authenticated;

select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
        'Laptop',
        'windows'
    )$$,
    '28000',
    'authenticated role without a user claim is rejected'
);

-- ---------------------------------------------------------------------------
-- User A registers and updates devices; direct DML stays denied
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

select test_helpers.assert_true(
    (select count(*) = 0 from public.devices),
    'A starts with no devices'
);

select test_helpers.expect_sqlstate(
    $$insert into public.devices (id, user_id, name)
       values (
           'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
           '11111111-1111-7111-8111-111111111111'::uuid,
           'Direct'
       )$$,
    '42501',
    'A cannot directly insert a device'
);
select test_helpers.expect_sqlstate(
    $$update public.devices set name = 'Hacked'$$,
    '42501',
    'A cannot directly update devices'
);
select test_helpers.expect_sqlstate(
    $$delete from public.devices$$,
    '42501',
    'A cannot directly delete devices'
);

select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
                '  Alice Laptop  ',
                ' windows '
            ) as payload
        )
        select (payload ->> 'id') = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'
           and (payload ->> 'name') = 'Alice Laptop'
           and (payload ->> 'platform') = 'windows'
           and (payload ->> 'is_primary')::boolean
           and payload -> 'client_version' = 'null'::jsonb
           and payload ->> 'created_at' is not null
           and payload ->> 'last_seen_at' is not null
        from result
    ),
    'first registered device is trimmed and becomes primary'
);

select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
                'Alice Phone',
                'linux',
                '1.0.0'
            ) as payload
        )
        select (payload ->> 'id') = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'
           and (payload ->> 'platform') = 'linux'
           and (payload ->> 'client_version') = '1.0.0'
           and not (payload ->> 'is_primary')::boolean
        from result
    ),
    'second device is registered without becoming primary'
);

select test_helpers.assert_true(
    (
        select count(*) = 2
           and count(*) filter (where is_primary and revoked_at is null) = 1
           and min(name) filter (where is_primary) = 'Alice Laptop'
        from public.devices
    ),
    'A has two own devices and exactly one primary'
);

select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
                'Alice Laptop Pro',
                'windows',
                '2.0.0'
            ) as payload
        )
        select (payload ->> 'name') = 'Alice Laptop Pro'
           and (payload ->> 'client_version') = '2.0.0'
           and (payload ->> 'is_primary')::boolean
        from result
    ),
    're-registering an owned device updates it and keeps primary status'
);
select test_helpers.assert_true(
    (
        select count(*) = 2
           and count(*) filter (where is_primary and revoked_at is null) = 1
        from public.devices
    ),
    're-registering does not create a second device or primary'
);

-- Validation failures leave existing devices untouched.
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
        '   ',
        'linux'
    )$$,
    '22023',
    'blank device name is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
        repeat('x', 81),
        'linux'
    )$$,
    '22023',
    'device name longer than 80 characters is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
        'Phone',
        '   '
    )$$,
    '22023',
    'blank device platform is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
        'Phone',
        repeat('p', 41)
    )$$,
    '22023',
    'device platform longer than 40 characters is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0002'::uuid,
        'Phone',
        'linux',
        repeat('v', 41)
    )$$,
    '22023',
    'client version longer than 40 characters is rejected'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(null::uuid, 'Phone', 'linux')$$,
    '22023',
    'missing device id is rejected'
);
select test_helpers.assert_true(
    (
        select count(*) = 2
           and count(*) filter (where is_primary and revoked_at is null) = 1
           and bool_and(name <> '')
        from public.devices
    ),
    'validation failures do not alter registered devices'
);

-- Boundary-length values are accepted.
select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0003'::uuid,
                repeat('n', 80),
                repeat('p', 40),
                repeat('v', 40)
            ) as payload
        )
        select char_length(payload ->> 'name') = 80
           and char_length(payload ->> 'platform') = 40
           and (payload ->> 'client_version') = repeat('v', 40)
           and not (payload ->> 'is_primary')::boolean
        from result
    ),
    'boundary-length device fields are accepted'
);

-- ---------------------------------------------------------------------------
-- User B cannot see or overwrite A's devices
-- ---------------------------------------------------------------------------

set local request.jwt.claim.sub = '22222222-2222-7222-8222-222222222222';

select test_helpers.assert_true(
    (select count(*) = 0 from public.devices),
    'B cannot select any of A devices'
);

select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'::uuid,
                'Bob Workstation',
                'windows'
            ) as payload
        )
        select (payload ->> 'id') = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'
           and (payload ->> 'is_primary')::boolean
        from result
    ),
    'B registers own first primary device'
);
select test_helpers.assert_true(
    (
        select count(*) = 1
           and bool_and(id = 'bbbbbbbb-bbbb-7bbb-8bbb-bbbbbbbbbbbb'::uuid)
           and bool_and(user_id = '22222222-2222-7222-8222-222222222222'::uuid)
        from public.devices
    ),
    'B sees only own device'
);

select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
        'Taken Over',
        'windows'
    )$$,
    '42501',
    'B cannot register or update A device id'
);
select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
        'Taken Over',
        'windows'
    )$$,
    '42501',
    'repeated cross-user device registration stays denied'
);

-- ---------------------------------------------------------------------------
-- Revocation, revoked device refusal and single-primary uniqueness
-- ---------------------------------------------------------------------------

reset role;
update public.devices
set revoked_at = now()
where id = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid;

set local role authenticated;
set local request.jwt.claim.sub = '11111111-1111-7111-8111-111111111111';

select test_helpers.expect_sqlstate(
    $$select public.register_device(
        'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0001'::uuid,
        'Revived Device',
        'windows'
    )$$,
    '42501',
    'a revoked device cannot be re-registered'
);

select test_helpers.assert_true(
    (
        with result as (
            select public.register_device(
                'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0004'::uuid,
                'Alice New Laptop',
                'windows'
            ) as payload
        )
        select (payload ->> 'id') = 'aaaaaaaa-aaaa-7aaa-8aaa-aaaaaaaa0004'
           and (payload ->> 'is_primary')::boolean
        from result
    ),
    'a new device becomes primary after the previous primary was revoked'
);
select test_helpers.assert_true(
    (
        select count(*) filter (where is_primary and revoked_at is null) = 1
        from public.devices
    ),
    'exactly one non-revoked primary remains for A'
);

reset role;
select test_helpers.expect_sqlstate(
    $$insert into public.devices (id, user_id, name, is_primary)
       values (
           'eeeeeeee-eeee-7eee-8eee-eeeeeeeeeeee'::uuid,
           '11111111-1111-7111-8111-111111111111'::uuid,
           'Duplicate Primary',
           true
       )$$,
    '23505',
    'partial unique index prevents two active primary devices for one user'
);

-- ---------------------------------------------------------------------------
-- Structural security assertions
-- ---------------------------------------------------------------------------

select test_helpers.assert_true(
    (
        select count(*) = 1 and bool_and(c.relrowsecurity)
        from pg_catalog.pg_class c
        join pg_catalog.pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'public'
          and c.relname = 'devices'
    ),
    'RLS is enabled on public.devices'
);

select test_helpers.assert_true(
    (
        select count(*) = 1
           and bool_and(p.polcmd = 'r')
           and bool_and(p.polroles = array['authenticated'::regrole::oid])
        from pg_catalog.pg_policy p
        join pg_catalog.pg_class c on c.oid = p.polrelid
        join pg_catalog.pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'public'
          and c.relname = 'devices'
    ),
    'devices has a single SELECT policy for authenticated only'
);

select test_helpers.assert_true(
    (
        select count(*) = 1
           and bool_and(i.indisunique)
           and bool_and(i.indpred is not null)
           and bool_and(
               pg_get_expr(i.indpred, i.indrelid) like '%is_primary%'
               and pg_get_expr(i.indpred, i.indrelid) like '%revoked_at IS NULL%'
           )
        from pg_catalog.pg_index i
        join pg_catalog.pg_class c on c.oid = i.indexrelid
        join pg_catalog.pg_namespace n on n.oid = c.relnamespace
        where n.nspname = 'public'
          and c.relname = 'devices_one_primary_idx'
    ),
    'partial unique primary-device index is present'
);

select test_helpers.assert_true(
    (
        select count(*) = 1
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
          and p.proname = 'register_device'
          and p.pronargs = 4
    ),
    'private.register_device is SECURITY DEFINER with pinned search_path'
);

select test_helpers.assert_true(
    (
        select count(*) = 1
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
          and p.proname = 'register_device'
          and p.pronargs = 4
    ),
    'public.register_device is SECURITY INVOKER with pinned search_path'
);

select test_helpers.assert_true(
    not has_table_privilege(
        'anon', 'public.devices', 'select,insert,update,delete'
    )
    and has_table_privilege('authenticated', 'public.devices', 'select')
    and not has_table_privilege(
        'authenticated', 'public.devices', 'insert,update,delete'
    ),
    'only authenticated SELECT is granted on public.devices'
);

select test_helpers.assert_true(
    not has_function_privilege(
        'anon', 'public.register_device(uuid,text,text,text)', 'execute'
    )
    and not has_function_privilege(
        'anon', 'private.register_device(uuid,text,text,text)', 'execute'
    )
    and has_function_privilege(
        'authenticated', 'public.register_device(uuid,text,text,text)', 'execute'
    )
    and has_function_privilege(
        'authenticated', 'private.register_device(uuid,text,text,text)', 'execute'
    ),
    'device RPCs are executable only by authenticated'
);

select test_helpers.assert_true(
    (
        select count(distinct user_id) = 2
        from public.devices
    ),
    'two separate test users were exercised'
);

rollback;

\echo 'Phase 4 devices verification passed.'
