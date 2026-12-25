-- Phase 3: minimal Supabase cloud foundation for two-person shared learning.
--
-- This migration creates only:
--   * user profiles;
--   * mutual connection requests / accepted connections;
--   * owner-scoped programme metadata;
--   * per-programme sharing permissions per accepted connection;
--   * allowlisted activity event summaries with idempotent client event IDs.
--
-- No lesson content, notes, quiz answers, quiz snapshots or device management
-- are stored here. Runtime clients never receive service-role credentials.

create schema if not exists private;
revoke all on schema private from public, anon, authenticated;
grant usage on schema private to authenticated;

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------

create table public.profiles (
    user_id uuid primary key default auth.uid() references auth.users(id) on delete cascade,
    display_name text not null check (char_length(btrim(display_name)) between 1 and 60),
    timezone text not null default 'Asia/Kolkata',
    daily_goal_minutes integer not null default 90
        check (daily_goal_minutes between 1 and 1440),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.learning_connections (
    id uuid primary key default gen_random_uuid(),
    user_a uuid not null references auth.users(id) on delete cascade,
    user_b uuid not null references auth.users(id) on delete cascade,
    requested_by uuid not null references auth.users(id) on delete cascade,
    user_a_consented_at timestamptz,
    user_b_consented_at timestamptz,
    created_at timestamptz not null default now(),
    revoked_at timestamptz,
    revoked_by uuid references auth.users(id) on delete set null,
    constraint learning_connections_pair_order check (user_a < user_b),
    constraint learning_connections_requester_member check (requested_by in (user_a, user_b)),
    constraint learning_connections_request_consent check (
        (requested_by = user_a and user_a_consented_at is not null)
        or (requested_by = user_b and user_b_consented_at is not null)
    ),
    constraint learning_connections_revocation_consistent check (
        (revoked_at is null and revoked_by is null)
        or (revoked_at is not null and revoked_by in (user_a, user_b))
    )
);

create unique index learning_connections_active_pair_idx
    on public.learning_connections (user_a, user_b)
    where revoked_at is null;

create index learning_connections_user_a_idx
    on public.learning_connections (user_a);

create index learning_connections_user_b_idx
    on public.learning_connections (user_b);

create table public.programmes (
    id uuid primary key,
    owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    client_key text not null check (char_length(client_key) between 1 and 120),
    title text not null check (char_length(title) between 1 and 120),
    total_days integer check (total_days is null or total_days > 0),
    total_activities integer not null default 0 check (total_activities >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (owner_id, client_key),
    unique (id, owner_id)
);

create table public.programme_visibility (
    programme_id uuid not null references public.programmes(id) on delete cascade,
    connection_id uuid not null references public.learning_connections(id) on delete cascade,
    shared boolean not null default false,
    updated_by uuid not null default auth.uid() references auth.users(id) on delete cascade,
    updated_at timestamptz not null default now(),
    primary key (programme_id, connection_id)
);

create index programme_visibility_connection_shared_idx
    on public.programme_visibility (connection_id, programme_id)
    where shared;

create table public.activity_events (
    id uuid primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null,
    event_type text not null check (event_type in (
        'activity_completed',
        'activity_undone',
        'quiz_attempt_recorded'
    )),
    activity_ref text not null check (char_length(activity_ref) between 1 and 200),
    activity_type text not null check (char_length(activity_type) between 1 and 80),
    revision integer not null check (revision >= 1),
    estimated_minutes integer not null default 0 check (estimated_minutes >= 0),
    occurred_at timestamptz not null,
    recorded_at timestamptz not null default now(),
    schema_version smallint not null default 1 check (schema_version = 1),
    summary jsonb not null default '{}'::jsonb check (jsonb_typeof(summary) = 'object'),
    attempt_ref uuid,
    constraint activity_events_programme_owner_fk
        foreign key (programme_id, user_id)
        references public.programmes(id, owner_id) on delete cascade,
    constraint activity_events_attempt_kind check (
        (event_type = 'quiz_attempt_recorded' and attempt_ref is not null)
        or (event_type <> 'quiz_attempt_recorded' and attempt_ref is null)
    ),
    constraint activity_events_quiz_summary_attempt check (
        attempt_ref is null
        or (
            summary ? 'attempt_ref'
            and summary->>'attempt_ref' = attempt_ref::text
        )
    )
);

create unique index activity_events_user_attempt_idx
    on public.activity_events (user_id, attempt_ref)
    where attempt_ref is not null;

create index activity_events_user_time_idx
    on public.activity_events (user_id, occurred_at desc);

create index activity_events_programme_time_idx
    on public.activity_events (programme_id, occurred_at desc);

-- ---------------------------------------------------------------------------
-- Timestamp / profile validation triggers
-- ---------------------------------------------------------------------------

create function private.touch_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    new.updated_at := now();
    return new;
end;
$$;

create function private.profiles_before_write()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
    if not exists (
        select 1
        from pg_catalog.pg_timezone_names tz
        where tz.name = new.timezone
    ) then
        raise exception 'invalid_timezone' using errcode = '22023';
    end if;
    new.display_name := btrim(new.display_name);
    new.updated_at := now();
    return new;
end;
$$;

create trigger profiles_before_write
before insert or update on public.profiles
for each row execute function private.profiles_before_write();

create trigger programmes_touch_updated_at
before update on public.programmes
for each row execute function private.touch_updated_at();

create trigger programme_visibility_touch_updated_at
before update on public.programme_visibility
for each row execute function private.touch_updated_at();

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------

alter table public.profiles enable row level security;
alter table public.learning_connections enable row level security;
alter table public.programmes enable row level security;
alter table public.programme_visibility enable row level security;
alter table public.activity_events enable row level security;

create policy profiles_select_own
on public.profiles for select
to authenticated
using (user_id = (select auth.uid()));

create policy profiles_insert_own
on public.profiles for insert
to authenticated
with check (user_id = (select auth.uid()));

create policy profiles_update_own
on public.profiles for update
to authenticated
using (user_id = (select auth.uid()))
with check (user_id = (select auth.uid()));

create policy learning_connections_select_member
on public.learning_connections for select
to authenticated
using (
    user_a = (select auth.uid())
    or user_b = (select auth.uid())
);

-- Owners can see their own visibility preferences. A partner can only see the
-- row while it is shared and the connection is accepted and active, so an
-- unshared programme's existence is not revealed. Only the programme owner
-- can change visibility, through set_programme_visibility.
create policy programme_visibility_select_owner_or_shared_partner
on public.programme_visibility for select
to authenticated
using (
    updated_by = (select auth.uid())
    or (
        shared
        and exists (
            select 1
            from public.learning_connections c
            where c.id = programme_visibility.connection_id
              and c.revoked_at is null
              and c.user_a_consented_at is not null
              and c.user_b_consented_at is not null
              and (
                  c.user_a = (select auth.uid())
                  or c.user_b = (select auth.uid())
              )
        )
    )
);

create policy programmes_select_own_or_shared
on public.programmes for select
to authenticated
using (
    owner_id = (select auth.uid())
    or exists (
        select 1
        from public.programme_visibility pv
        join public.learning_connections c on c.id = pv.connection_id
        where pv.programme_id = programmes.id
          and pv.shared
          and c.revoked_at is null
          and c.user_a_consented_at is not null
          and c.user_b_consented_at is not null
          and (
              (c.user_a = (select auth.uid()) and c.user_b = programmes.owner_id)
              or (c.user_b = (select auth.uid()) and c.user_a = programmes.owner_id)
          )
    )
);

create policy programmes_insert_own
on public.programmes for insert
to authenticated
with check (owner_id = (select auth.uid()));

create policy programmes_update_own
on public.programmes for update
to authenticated
using (owner_id = (select auth.uid()))
with check (owner_id = (select auth.uid()));

create policy programmes_delete_own
on public.programmes for delete
to authenticated
using (owner_id = (select auth.uid()));

create policy activity_events_select_own_or_shared
on public.activity_events for select
to authenticated
using (
    user_id = (select auth.uid())
    or exists (
        select 1
        from public.programme_visibility pv
        join public.learning_connections c on c.id = pv.connection_id
        where pv.programme_id = activity_events.programme_id
          and pv.shared
          and c.revoked_at is null
          and c.user_a_consented_at is not null
          and c.user_b_consented_at is not null
          and (
              (c.user_a = (select auth.uid()) and c.user_b = activity_events.user_id)
              or (c.user_b = (select auth.uid()) and c.user_a = activity_events.user_id)
          )
    )
);

-- ---------------------------------------------------------------------------
-- Internal helpers (private schema is not exposed through the Data API)
-- ---------------------------------------------------------------------------

create function private.is_uuid(p_value text)
returns boolean
language sql
immutable
set search_path = ''
as $$
    select p_value is not null and p_value ~*
        '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$';
$$;

create function private.is_nonnegative_integer(p_value jsonb)
returns boolean
language sql
immutable
set search_path = ''
as $$
    select p_value is not null
        and jsonb_typeof(p_value) = 'number'
        and (p_value #>> '{}') ~ '^[0-9]{1,9}$';
$$;

create function private.is_positive_integer(p_value jsonb)
returns boolean
language sql
immutable
set search_path = ''
as $$
    select private.is_nonnegative_integer(p_value)
        and (p_value #>> '{}')::integer >= 1;
$$;

create function private.is_valid_event_summary(
    p_event_type text,
    p_summary jsonb,
    p_attempt_ref uuid
)
returns boolean
language plpgsql
immutable
set search_path = ''
as $$
declare
    v_week integer;
    v_day integer;
    v_score integer;
    v_max_score integer;
    v_scoring_version integer;
    v_percentage numeric;
    v_content_version text;
begin
    if p_summary is null or jsonb_typeof(p_summary) <> 'object' then
        return false;
    end if;

    if p_event_type in ('activity_completed', 'activity_undone') then
        if p_attempt_ref is not null then
            return false;
        end if;
        if exists (
            select 1
            from jsonb_object_keys(p_summary) k
            where k not in ('title', 'week', 'day', 'project_id', 'milestone_id')
        ) then
            return false;
        end if;
    elsif p_event_type = 'quiz_attempt_recorded' then
        if p_attempt_ref is null then
            return false;
        end if;
        if exists (
            select 1
            from jsonb_object_keys(p_summary) k
            where k not in (
                'title', 'week', 'day', 'project_id', 'milestone_id',
                'quiz_id', 'attempt_ref', 'score', 'max_score', 'passed',
                'percentage', 'content_version', 'scoring_version'
            )
        ) then
            return false;
        end if;
    else
        return false;
    end if;

    if jsonb_typeof(p_summary->'title') is distinct from 'string'
        or char_length(p_summary->>'title') not between 1 and 200
        or not private.is_nonnegative_integer(p_summary->'week')
        or not private.is_nonnegative_integer(p_summary->'day')
    then
        return false;
    end if;
    v_week := (p_summary->>'week')::integer;
    v_day := (p_summary->>'day')::integer;
    if v_week < 0 or v_day < 0 then
        return false;
    end if;

    if p_summary ? 'project_id' then
        if jsonb_typeof(p_summary->'project_id') is distinct from 'string'
            or char_length(p_summary->>'project_id') not between 1 and 120
        then
            return false;
        end if;
    end if;
    if p_summary ? 'milestone_id' then
        if jsonb_typeof(p_summary->'milestone_id') is distinct from 'string'
            or char_length(p_summary->>'milestone_id') not between 1 and 120
        then
            return false;
        end if;
    end if;

    if p_event_type <> 'quiz_attempt_recorded' then
        return true;
    end if;

    if not (p_summary ?& array[
        'quiz_id', 'attempt_ref', 'score', 'max_score', 'passed',
        'percentage', 'content_version', 'scoring_version'
    ]) then
        return false;
    end if;

    if jsonb_typeof(p_summary->'quiz_id') is distinct from 'string'
        or char_length(p_summary->>'quiz_id') not between 1 and 120
    then
        return false;
    end if;
    if jsonb_typeof(p_summary->'attempt_ref') is distinct from 'string'
        or p_summary->>'attempt_ref' <> p_attempt_ref::text
    then
        return false;
    end if;
    if jsonb_typeof(p_summary->'content_version') is distinct from 'string'
        or char_length(p_summary->>'content_version') not between 1 and 100
    then
        return false;
    end if;
    if not private.is_nonnegative_integer(p_summary->'score')
        or not private.is_positive_integer(p_summary->'max_score')
        or not private.is_positive_integer(p_summary->'scoring_version')
    then
        return false;
    end if;
    v_score := (p_summary->>'score')::integer;
    v_max_score := (p_summary->>'max_score')::integer;
    v_scoring_version := (p_summary->>'scoring_version')::integer;
    if v_score > v_max_score or v_scoring_version < 1 then
        return false;
    end if;
    if jsonb_typeof(p_summary->'passed') is distinct from 'boolean' then
        return false;
    end if;
    if jsonb_typeof(p_summary->'percentage') is distinct from 'number' then
        return false;
    end if;
    begin
        v_percentage := (p_summary->>'percentage')::numeric;
    exception when others then
        return false;
    end;
    if v_percentage < 0 or v_percentage > 100 then
        return false;
    end if;
    v_content_version := p_summary->>'content_version';
    return char_length(v_content_version) between 1 and 100;
end;
$$;

-- ---------------------------------------------------------------------------
-- Connection RPC implementations (SECURITY DEFINER, auth.uid() only)
-- ---------------------------------------------------------------------------

create function private.request_connection(p_partner_user_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_a uuid;
    v_b uuid;
    v_id uuid;
    v_now timestamptz := now();
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_partner_user_id is null or p_partner_user_id = v_uid then
        raise exception 'invalid_partner' using errcode = '22023';
    end if;
    if not exists (
        select 1 from auth.users u where u.id = p_partner_user_id
    ) then
        raise exception 'partner_not_found' using errcode = 'P0002';
    end if;

    if v_uid < p_partner_user_id then
        v_a := v_uid;
        v_b := p_partner_user_id;
    else
        v_a := p_partner_user_id;
        v_b := v_uid;
    end if;

    select c.id into v_id
    from public.learning_connections c
    where c.user_a = v_a and c.user_b = v_b and c.revoked_at is null;
    if v_id is not null then
        return v_id;
    end if;

    begin
        insert into public.learning_connections (
            user_a, user_b, requested_by,
            user_a_consented_at, user_b_consented_at, created_at
        ) values (
            v_a,
            v_b,
            v_uid,
            case when v_uid = v_a then v_now else null end,
            case when v_uid = v_b then v_now else null end,
            v_now
        )
        returning id into v_id;
    exception when unique_violation then
        select c.id into v_id
        from public.learning_connections c
        where c.user_a = v_a and c.user_b = v_b and c.revoked_at is null;
        if v_id is null then
            raise;
        end if;
    end;
    return v_id;
end;
$$;

create function private.respond_connection(
    p_connection_id uuid,
    p_accept boolean
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_user_a uuid;
    v_user_b uuid;
    v_requested_by uuid;
    v_a_consent timestamptz;
    v_b_consent timestamptz;
    v_revoked_at timestamptz;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_connection_id is null or p_accept is null then
        raise exception 'invalid_request' using errcode = '22023';
    end if;

    select c.user_a, c.user_b, c.requested_by,
           c.user_a_consented_at, c.user_b_consented_at, c.revoked_at
    into v_user_a, v_user_b, v_requested_by,
         v_a_consent, v_b_consent, v_revoked_at
    from public.learning_connections c
    where c.id = p_connection_id
    for update;

    if not found or (v_uid <> v_user_a and v_uid <> v_user_b) then
        raise exception 'connection_not_found' using errcode = 'P0002';
    end if;
    if v_revoked_at is not null then
        raise exception 'connection_inactive' using errcode = 'P0001';
    end if;
    if v_requested_by = v_uid then
        raise exception 'cannot_respond_to_own_request' using errcode = '42501';
    end if;
    if v_a_consent is not null and v_b_consent is not null then
        raise exception 'connection_already_accepted' using errcode = 'P0001';
    end if;

    if p_accept then
        update public.learning_connections
        set user_a_consented_at = case
                when v_user_a = v_uid then now()
                else user_a_consented_at
            end,
            user_b_consented_at = case
                when v_user_b = v_uid then now()
                else user_b_consented_at
            end
        where id = p_connection_id;
    else
        update public.learning_connections
        set revoked_at = now(), revoked_by = v_uid
        where id = p_connection_id;
    end if;
end;
$$;

create function private.revoke_connection(p_connection_id uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_user_a uuid;
    v_user_b uuid;
    v_revoked_at timestamptz;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_connection_id is null then
        raise exception 'invalid_request' using errcode = '22023';
    end if;

    select c.user_a, c.user_b, c.revoked_at
    into v_user_a, v_user_b, v_revoked_at
    from public.learning_connections c
    where c.id = p_connection_id
    for update;

    if not found or (v_uid <> v_user_a and v_uid <> v_user_b) then
        raise exception 'connection_not_found' using errcode = 'P0002';
    end if;
    if v_revoked_at is not null then
        raise exception 'connection_inactive' using errcode = 'P0001';
    end if;

    update public.learning_connections
    set revoked_at = now(), revoked_by = v_uid
    where id = p_connection_id;
end;
$$;

create function private.set_programme_visibility(
    p_programme_id uuid,
    p_connection_id uuid,
    p_shared boolean
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_programme_id is null or p_connection_id is null or p_shared is null then
        raise exception 'invalid_request' using errcode = '22023';
    end if;

    if not exists (
        select 1
        from public.programmes p
        where p.id = p_programme_id and p.owner_id = v_uid
    ) then
        raise exception 'programme_not_found' using errcode = 'P0002';
    end if;

    if not exists (
        select 1
        from public.learning_connections c
        where c.id = p_connection_id
          and c.revoked_at is null
          and c.user_a_consented_at is not null
          and c.user_b_consented_at is not null
          and (c.user_a = v_uid or c.user_b = v_uid)
    ) then
        raise exception 'connection_not_active' using errcode = 'P0001';
    end if;

    insert into public.programme_visibility (
        programme_id, connection_id, shared, updated_by, updated_at
    ) values (
        p_programme_id, p_connection_id, p_shared, v_uid, now()
    )
    on conflict (programme_id, connection_id) do update
    set shared = excluded.shared,
        updated_by = excluded.updated_by,
        updated_at = excluded.updated_at;
end;
$$;

create function private.ingest_activity_events(p_events jsonb)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_item jsonb;
    v_results jsonb := '[]'::jsonb;
    v_status text;
    v_id_text text;
    v_id uuid;
    v_programme_id uuid;
    v_programme_owner uuid;
    v_event_type text;
    v_activity_ref text;
    v_activity_type text;
    v_revision_text text;
    v_revision integer;
    v_minutes_text text;
    v_minutes integer;
    v_occurred_text text;
    v_occurred_at timestamptz;
    v_summary jsonb;
    v_attempt_text text;
    v_attempt_ref uuid;
    v_existing_user uuid;
    v_rows integer;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_events is null or jsonb_typeof(p_events) <> 'array' then
        raise exception 'events_must_be_array' using errcode = '22023';
    end if;
    if jsonb_array_length(p_events) > 200 then
        raise exception 'too_many_events' using errcode = '22023';
    end if;

    for v_item in
        select value from jsonb_array_elements(p_events)
    loop
        v_status := 'invalid';
        v_id_text := null;
        v_id := null;
        v_programme_id := null;
        v_programme_owner := null;
        v_event_type := null;
        v_activity_ref := null;
        v_activity_type := null;
        v_revision_text := null;
        v_revision := null;
        v_minutes_text := null;
        v_minutes := null;
        v_occurred_text := null;
        v_occurred_at := null;
        v_summary := null;
        v_attempt_text := null;
        v_attempt_ref := null;
        v_existing_user := null;

        if jsonb_typeof(v_item) is distinct from 'object' then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', null, 'status', 'invalid')
            );
            continue;
        end if;

        v_id_text := v_item->>'id';
        if exists (
            select 1
            from jsonb_object_keys(v_item) k
            where k not in (
                'id', 'programme_id', 'event_type', 'activity_ref',
                'activity_type', 'revision', 'estimated_minutes',
                'occurred_at', 'summary', 'attempt_ref'
            )
        ) then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'invalid')
            );
            continue;
        end if;

        v_event_type := v_item->>'event_type';
        v_activity_ref := v_item->>'activity_ref';
        v_activity_type := v_item->>'activity_type';
        v_revision_text := v_item->>'revision';
        v_minutes_text := v_item->>'estimated_minutes';
        v_occurred_text := v_item->>'occurred_at';
        v_summary := v_item->'summary';
        v_attempt_text := v_item->>'attempt_ref';

        if not private.is_uuid(v_id_text)
            or jsonb_typeof(v_item->'programme_id') is distinct from 'string'
            or not private.is_uuid(v_item->>'programme_id')
            or jsonb_typeof(v_item->'event_type') is distinct from 'string'
            or v_event_type not in (
                'activity_completed',
                'activity_undone',
                'quiz_attempt_recorded'
            )
            or jsonb_typeof(v_item->'activity_ref') is distinct from 'string'
            or char_length(v_activity_ref) not between 1 and 200
            or jsonb_typeof(v_item->'activity_type') is distinct from 'string'
            or char_length(v_activity_type) not between 1 and 80
            or not private.is_positive_integer(v_item->'revision')
            or not private.is_nonnegative_integer(v_item->'estimated_minutes')
            or jsonb_typeof(v_item->'occurred_at') is distinct from 'string'
            or jsonb_typeof(v_item->'summary') is distinct from 'object'
        then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'invalid')
            );
            continue;
        end if;

        if v_event_type = 'quiz_attempt_recorded' then
            if jsonb_typeof(v_item->'attempt_ref') is distinct from 'string'
                or not private.is_uuid(v_attempt_text)
            then
                v_results := v_results || jsonb_build_array(
                    jsonb_build_object('id', v_id_text, 'status', 'invalid')
                );
                continue;
            end if;
        elsif v_attempt_text is not null then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'invalid')
            );
            continue;
        end if;

        begin
            v_occurred_at := v_occurred_text::timestamptz;
        exception when others then
            v_occurred_at := null;
        end;
        if v_occurred_at is null then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'invalid')
            );
            continue;
        end if;

        v_id := v_id_text::uuid;
        v_programme_id := (v_item->>'programme_id')::uuid;
        v_revision := v_revision_text::integer;
        v_minutes := v_minutes_text::integer;
        if v_attempt_text is not null then
            v_attempt_ref := v_attempt_text::uuid;
        end if;

        if not private.is_valid_event_summary(
            v_event_type, v_summary, v_attempt_ref
        ) then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'invalid')
            );
            continue;
        end if;

        select p.owner_id into v_programme_owner
        from public.programmes p
        where p.id = v_programme_id;
        if v_programme_owner is null or v_programme_owner <> v_uid then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'not_owner')
            );
            continue;
        end if;

        select e.user_id into v_existing_user
        from public.activity_events e
        where e.id = v_id;
        if v_existing_user is not null then
            v_status := case
                when v_existing_user = v_uid then 'duplicate'
                else 'conflict'
            end;
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', v_status)
            );
            continue;
        end if;

        if v_attempt_ref is not null and exists (
            select 1
            from public.activity_events e
            where e.user_id = v_uid and e.attempt_ref = v_attempt_ref
        ) then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'duplicate')
            );
            continue;
        end if;

        if not exists (
            select 1
            from public.programme_visibility pv
            join public.learning_connections c on c.id = pv.connection_id
            where pv.programme_id = v_programme_id
              and pv.shared
              and c.revoked_at is null
              and c.user_a_consented_at is not null
              and c.user_b_consented_at is not null
              and (c.user_a = v_uid or c.user_b = v_uid)
        ) then
            v_results := v_results || jsonb_build_array(
                jsonb_build_object('id', v_id_text, 'status', 'not_shared')
            );
            continue;
        end if;

        insert into public.activity_events (
            id, user_id, programme_id, event_type, activity_ref,
            activity_type, revision, estimated_minutes, occurred_at,
            summary, attempt_ref
        ) values (
            v_id, v_uid, v_programme_id, v_event_type, v_activity_ref,
            v_activity_type, v_revision, v_minutes, v_occurred_at,
            v_summary, v_attempt_ref
        )
        on conflict do nothing;

        get diagnostics v_rows = row_count;
        if v_rows = 1 then
            v_status := 'accepted';
        else
            select e.user_id into v_existing_user
            from public.activity_events e
            where e.id = v_id;
            if v_existing_user is not null and v_existing_user <> v_uid then
                v_status := 'conflict';
            else
                v_status := 'duplicate';
            end if;
        end if;

        v_results := v_results || jsonb_build_array(
            jsonb_build_object('id', v_id_text, 'status', v_status)
        );
    end loop;

    return v_results;
end;
$$;

-- ---------------------------------------------------------------------------
-- Public Data API RPC entry points (SECURITY INVOKER wrappers only)
-- ---------------------------------------------------------------------------

create function public.request_connection(p_partner_user_id uuid)
returns uuid
language sql
security invoker
set search_path = ''
as $$
    select private.request_connection(p_partner_user_id);
$$;

create function public.respond_connection(
    p_connection_id uuid,
    p_accept boolean
)
returns void
language sql
security invoker
set search_path = ''
as $$
    select private.respond_connection(p_connection_id, p_accept);
$$;

create function public.revoke_connection(p_connection_id uuid)
returns void
language sql
security invoker
set search_path = ''
as $$
    select private.revoke_connection(p_connection_id);
$$;

create function public.set_programme_visibility(
    p_programme_id uuid,
    p_connection_id uuid,
    p_shared boolean
)
returns void
language sql
security invoker
set search_path = ''
as $$
    select private.set_programme_visibility(
        p_programme_id, p_connection_id, p_shared
    );
$$;

create function public.ingest_activity_events(p_events jsonb)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
    select private.ingest_activity_events(p_events);
$$;

-- ---------------------------------------------------------------------------
-- Explicit grants (default deny for anon; least privilege for authenticated)
-- ---------------------------------------------------------------------------

revoke all on table
    public.profiles,
    public.learning_connections,
    public.programmes,
    public.programme_visibility,
    public.activity_events
from public, anon, authenticated;

grant select on table public.profiles to authenticated;
grant insert on table public.profiles to authenticated;
grant update (display_name, timezone, daily_goal_minutes)
    on table public.profiles to authenticated;
grant select on table public.learning_connections to authenticated;
grant select, insert, delete on table public.programmes to authenticated;
grant update (client_key, title, total_days, total_activities)
    on table public.programmes to authenticated;
grant select on table public.programme_visibility to authenticated;
grant select on table public.activity_events to authenticated;

revoke all on function
    private.is_uuid(text),
    private.is_nonnegative_integer(jsonb),
    private.is_positive_integer(jsonb),
    private.is_valid_event_summary(text, jsonb, uuid),
    private.touch_updated_at(),
    private.profiles_before_write()
from public, anon, authenticated;

revoke all on function
    private.request_connection(uuid),
    private.respond_connection(uuid, boolean),
    private.revoke_connection(uuid),
    private.set_programme_visibility(uuid, uuid, boolean),
    private.ingest_activity_events(jsonb)
from public, anon, authenticated;

grant execute on function
    private.request_connection(uuid),
    private.respond_connection(uuid, boolean),
    private.revoke_connection(uuid),
    private.set_programme_visibility(uuid, uuid, boolean),
    private.ingest_activity_events(jsonb)
to authenticated;

revoke all on function
    public.request_connection(uuid),
    public.respond_connection(uuid, boolean),
    public.revoke_connection(uuid),
    public.set_programme_visibility(uuid, uuid, boolean),
    public.ingest_activity_events(jsonb)
from public, anon, authenticated;

grant execute on function
    public.request_connection(uuid),
    public.respond_connection(uuid, boolean),
    public.revoke_connection(uuid),
    public.set_programme_visibility(uuid, uuid, boolean),
    public.ingest_activity_events(jsonb)
to authenticated;
