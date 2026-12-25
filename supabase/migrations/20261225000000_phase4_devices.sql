-- Phase 4: initial primary device registration.
--
-- Additive migration; the committed Phase 3 migration remains unchanged.
-- Runtime clients can only read their own device rows and register through the
-- SECURITY INVOKER wrapper below. No direct INSERT/UPDATE/DELETE grant exists.

create table public.devices (
    id uuid primary key,
    user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
    name text not null check (char_length(btrim(name)) between 1 and 80),
    platform text not null default 'windows'
        check (char_length(btrim(platform)) between 1 and 40),
    client_version text check (
        client_version is null or char_length(client_version) between 1 and 40
    ),
    is_primary boolean not null default false,
    created_at timestamptz not null default now(),
    last_seen_at timestamptz,
    revoked_at timestamptz,
    replaced_by uuid references public.devices(id) on delete set null,
    replaces_device_id uuid references public.devices(id) on delete set null,
    replacement_requested_at timestamptz,
    outbox_drained_at timestamptz,
    replacement_confirmed_at timestamptz
);

create index devices_user_idx on public.devices (user_id);

create unique index devices_one_primary_idx
    on public.devices (user_id)
    where is_primary and revoked_at is null;

alter table public.devices enable row level security;

create policy devices_select_own
on public.devices for select
to authenticated
using (user_id = (select auth.uid()));

create function private.register_device(
    p_device_id uuid,
    p_name text,
    p_platform text default 'windows',
    p_client_version text default null
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_name text := btrim(coalesce(p_name, ''));
    v_platform text := btrim(coalesce(p_platform, ''));
    v_client_version text := nullif(btrim(coalesce(p_client_version, '')), '');
    v_has_primary boolean := false;
    v_device public.devices%rowtype;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_device_id is null then
        raise exception 'invalid_device_id' using errcode = '22023';
    end if;
    if char_length(v_name) not between 1 and 80 then
        raise exception 'invalid_device_name' using errcode = '22023';
    end if;
    if char_length(v_platform) not between 1 and 40 then
        raise exception 'invalid_device_platform' using errcode = '22023';
    end if;
    if v_client_version is not null and char_length(v_client_version) > 40 then
        raise exception 'invalid_client_version' using errcode = '22023';
    end if;

    -- Serialise device registration per authenticated learner so two first
    -- registrations cannot both decide they are primary.
    perform pg_advisory_xact_lock(
        hashtextextended('public.devices:' || v_uid::text, 0)
    );

    select *
    into v_device
    from public.devices d
    where d.id = p_device_id
    for update;

    if found then
        if v_device.user_id <> v_uid then
            raise exception 'device_unavailable' using errcode = '42501';
        end if;
        if v_device.revoked_at is not null then
            raise exception 'device_revoked' using errcode = '42501';
        end if;
        update public.devices d
        set name = v_name,
            platform = v_platform,
            client_version = v_client_version,
            last_seen_at = now()
        where d.id = p_device_id
        returning * into v_device;
    else
        select exists (
            select 1
            from public.devices d
            where d.user_id = v_uid
              and d.is_primary
              and d.revoked_at is null
        ) into v_has_primary;

        insert into public.devices (
            id, user_id, name, platform, client_version, is_primary, last_seen_at
        ) values (
            p_device_id, v_uid, v_name, v_platform, v_client_version,
            not v_has_primary, now()
        )
        returning * into v_device;
    end if;

    return jsonb_build_object(
        'id', v_device.id,
        'name', v_device.name,
        'platform', v_device.platform,
        'client_version', v_device.client_version,
        'is_primary', v_device.is_primary,
        'created_at', v_device.created_at,
        'last_seen_at', v_device.last_seen_at
    );
end;
$$;

create function public.register_device(
    p_device_id uuid,
    p_name text,
    p_platform text default 'windows',
    p_client_version text default null
)
returns jsonb
language sql
security invoker
set search_path = ''
as $$
    select private.register_device(
        p_device_id, p_name, p_platform, p_client_version
    );
$$;

revoke all on table public.devices from public, anon, authenticated;
grant select on table public.devices to authenticated;

revoke all on function
    private.register_device(uuid, text, text, text)
from public, anon, authenticated;

grant execute on function
    private.register_device(uuid, text, text, text)
to authenticated;

revoke all on function
    public.register_device(uuid, text, text, text)
from public, anon, authenticated;

grant execute on function
    public.register_device(uuid, text, text, text)
to authenticated;
