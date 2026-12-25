-- Phase 6: secure, read-only shared learner dashboard.
--
-- Aggregates exist only in the RPC result. Private programmes and raw private
-- records are never exposed. All access is limited to one active mutual
-- connection and programmes explicitly shared for that connection.

create schema if not exists private;

create function private.get_shared_dashboard(p_connection_id uuid default null)
returns jsonb
language plpgsql
security definer
set search_path = ''
stable
as $$
declare
    v_uid uuid := auth.uid();
    v_connection record;
    v_partner uuid;
    v_now timestamptz := now();
    v_learners jsonb := '[]'::jsonb;
    v_programmes jsonb := '[]'::jsonb;
    v_timeline jsonb := '[]'::jsonb;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;

    if p_connection_id is null then
        select c.* into v_connection
        from public.learning_connections c
        where c.revoked_at is null
          and c.user_a_consented_at is not null
          and c.user_b_consented_at is not null
          and (c.user_a = v_uid or c.user_b = v_uid)
        order by c.created_at asc, c.id asc
        limit 1;
    else
        select c.* into v_connection
        from public.learning_connections c
        where c.id = p_connection_id
          and c.revoked_at is null
          and c.user_a_consented_at is not null
          and c.user_b_consented_at is not null
          and (c.user_a = v_uid or c.user_b = v_uid);
    end if;

    if v_connection is null then
        return jsonb_build_object(
            'connection', null,
            'learners', '[]'::jsonb,
            'programmes', '[]'::jsonb,
            'timeline', '[]'::jsonb,
            'generated_at', v_now,
            'empty_reason', 'no_active_connection'
        );
    end if;

    v_partner := case
        when v_connection.user_a = v_uid then v_connection.user_b
        else v_connection.user_a
    end;

    if not exists (
        select 1
        from public.programme_visibility pv
        join public.programmes p on p.id = pv.programme_id
        where pv.connection_id = v_connection.id
          and pv.shared
          and p.owner_id in (v_uid, v_partner)
    ) then
        return jsonb_build_object(
            'connection', jsonb_build_object(
                'id', v_connection.id,
                'partner_user_id', v_partner,
                'created_at', v_connection.created_at,
                'active', true
            ),
            'learners', '[]'::jsonb,
            'programmes', '[]'::jsonb,
            'timeline', '[]'::jsonb,
            'generated_at', v_now,
            'empty_reason', 'no_shared_programmes'
        );
    end if;

    with
    shared_programmes as (
        select distinct p.id, p.owner_id, p.title,
                        p.total_days, p.total_activities
        from public.programme_visibility pv
        join public.programmes p on p.id = pv.programme_id
        where pv.connection_id = v_connection.id
          and pv.shared
          and p.owner_id in (v_uid, v_partner)
    ),
    latest_states as (
        select distinct on (e.user_id, e.programme_id, e.activity_ref)
               e.user_id,
               e.programme_id,
               e.activity_ref,
               e.event_type,
               e.revision,
               e.estimated_minutes,
               e.occurred_at,
               e.summary
        from public.activity_events e
        join shared_programmes sp
          on sp.id = e.programme_id and sp.owner_id = e.user_id
        where e.user_id in (v_uid, v_partner)
          and e.event_type in ('activity_completed', 'activity_undone')
        order by e.user_id, e.programme_id, e.activity_ref,
                 e.revision desc, e.occurred_at desc, e.id desc
    ),
    quiz_states as (
        select distinct e.user_id, e.programme_id, e.activity_ref
        from public.activity_events e
        join shared_programmes sp
          on sp.id = e.programme_id and sp.owner_id = e.user_id
        where e.user_id in (v_uid, v_partner)
          and e.event_type = 'quiz_attempt_recorded'
          and e.estimated_minutes > 0
    ),
    learner_profiles as (
        select u.user_id,
               u.display_name,
               u.timezone,
               (u.user_id = v_uid) as is_current_learner
        from public.profiles u
        where u.user_id in (v_uid, v_partner)
    ),
    learner_metrics as (
        select lp.*,
               (
                   select count(*)
                   from latest_states ls
                   where ls.user_id = lp.user_id
                     and ls.event_type = 'activity_completed'
               )::integer
               + (
                   select count(*)
                   from quiz_states qs
                   where qs.user_id = lp.user_id
               )::integer as overall_completed,
               (
                   select coalesce(sum(sp.total_activities), 0)
                   from shared_programmes sp
                   where sp.owner_id = lp.user_id
               )::integer as overall_total,
               (
                   select coalesce(sum(distinct ls.estimated_minutes), 0)
                   from latest_states ls
                   where ls.user_id = lp.user_id
                     and ls.event_type = 'activity_completed'
               )::bigint as completed_minutes
        from learner_profiles lp
    ),
    learner_output as (
        select lm.*,
               (
                   select count(*)
                   from public.activity_events x
                   where x.user_id = lm.user_id
                     and x.event_type = 'activity_completed'
                     and (x.occurred_at at time zone lm.timezone)::date
                         = (v_now at time zone lm.timezone)::date
               )::integer as today_completed,
               (
                   select count(*)
                   from public.activity_events x
                   where x.user_id = lm.user_id
                     and x.event_type = 'quiz_attempt_recorded'
                     and (x.occurred_at at time zone lm.timezone)::date
                         = (v_now at time zone lm.timezone)::date
               )::integer as today_quiz_attempts,
               (
                   select count(*)
                   from public.activity_events x
                   where x.user_id = lm.user_id
                     and x.event_type = 'quiz_attempt_recorded'
                     and coalesce((x.summary->>'passed')::boolean, false)
                     and (x.occurred_at at time zone lm.timezone)::date
                         = (v_now at time zone lm.timezone)::date
               )::integer as today_quiz_passed,
               (
                   select count(distinct (x.occurred_at at time zone lm.timezone)::date)
                   from public.activity_events x
                   join shared_programmes sp
                     on sp.id = x.programme_id and sp.owner_id = x.user_id
                   where x.user_id = lm.user_id
                     and (x.occurred_at at time zone lm.timezone)::date
                         between (
                             (v_now at time zone lm.timezone)::date
                             - (((case
                                   when extract(dow from (v_now at time zone lm.timezone)::date)::integer = 0
                                   then 7
                                   else extract(dow from (v_now at time zone lm.timezone)::date)::integer
                                 end) - 1) * interval '1 day')
                         ) and (v_now at time zone lm.timezone)::date
               )::integer as active_days,
               (
                   with recursive streak_dates(d) as (
                       select distinct (x.occurred_at at time zone lm.timezone)::date
                       from public.activity_events x
                       join shared_programmes sp
                         on sp.id = x.programme_id and sp.owner_id = x.user_id
                       where x.user_id = lm.user_id
                   ), streak_days(d) as (
                       select (v_now at time zone lm.timezone)::date
                       where exists (
                           select 1 from streak_dates s
                           where s.d = (v_now at time zone lm.timezone)::date
                       )
                       union all
                       select sd.d - 1
                       from streak_days sd
                       where exists (
                           select 1 from streak_dates s
                           where s.d = sd.d - 1
                       )
                   )
                   select count(*) from streak_days
               )::integer as streak,
               (
                   select round(
                       count(distinct (x.occurred_at at time zone lm.timezone)::date) * 100.0 / 7
                   )
                   from public.activity_events x
                   join shared_programmes sp
                     on sp.id = x.programme_id and sp.owner_id = x.user_id
                   where x.user_id = lm.user_id
                     and (x.occurred_at at time zone lm.timezone)::date
                         between (
                             (v_now at time zone lm.timezone)::date
                             - (((case
                                   when extract(dow from (v_now at time zone lm.timezone)::date)::integer = 0
                                   then 7
                                   else extract(dow from (v_now at time zone lm.timezone)::date)::integer
                                 end) - 1) * interval '1 day')
                         ) and (v_now at time zone lm.timezone)::date
               )::integer as consistency_percent
        from learner_metrics lm
    )
    select coalesce(jsonb_agg(
        jsonb_build_object(
            'user_id', lo.user_id,
            'display_name', lo.display_name,
            'timezone', lo.timezone,
            'is_current_learner', lo.is_current_learner,
            'today', jsonb_build_object(
                'completed', lo.today_completed,
                'quiz_attempts', lo.today_quiz_attempts,
                'quiz_passed', lo.today_quiz_passed
            ),
            'week', jsonb_build_object(
                'active_days', lo.active_days,
                'completed', (
                    select count(*)
                    from latest_states ls
                    where ls.user_id = lo.user_id
                      and ls.event_type = 'activity_completed'
                )
            ),
            'streak', lo.streak,
            'consistency_percent', lo.consistency_percent,
            'overall', jsonb_build_object(
                'completed', lo.overall_completed,
                'total', lo.overall_total,
                'percent', case
                    when lo.overall_total > 0
                    then round(lo.overall_completed * 100.0 / lo.overall_total)
                    else 0
                end,
                'estimated_minutes', lo.completed_minutes
            )
        ) order by lo.is_current_learner desc, lo.display_name asc
    ), '[]'::jsonb)
    into v_learners
    from learner_output lo;

    with
    shared_programmes as (
        select distinct p.id, p.owner_id, p.title,
                        p.total_days, p.total_activities
        from public.programme_visibility pv
        join public.programmes p on p.id = pv.programme_id
        where pv.connection_id = v_connection.id
          and pv.shared
          and p.owner_id in (v_uid, v_partner)
    ),
    latest_states as (
        select distinct on (e.user_id, e.programme_id, e.activity_ref)
               e.user_id,
               e.programme_id,
               e.activity_ref,
               e.event_type,
               e.revision,
               e.estimated_minutes,
               e.occurred_at,
               e.summary
        from public.activity_events e
        join shared_programmes sp
          on sp.id = e.programme_id and sp.owner_id = e.user_id
        where e.user_id in (v_uid, v_partner)
          and e.event_type in ('activity_completed', 'activity_undone')
        order by e.user_id, e.programme_id, e.activity_ref,
                 e.revision desc, e.occurred_at desc, e.id desc
    ),
    quiz_states as (
        select distinct e.user_id, e.programme_id, e.activity_ref
        from public.activity_events e
        join shared_programmes sp
          on sp.id = e.programme_id and sp.owner_id = e.user_id
        where e.user_id in (v_uid, v_partner)
          and e.event_type = 'quiz_attempt_recorded'
          and e.estimated_minutes > 0
    )
    select coalesce(jsonb_agg(
        jsonb_build_object(
            'programme_id', sp.id,
            'title', sp.title,
            'owner_user_id', sp.owner_id,
            'completed', (
                select count(*)
                from latest_states ls
                where ls.programme_id = sp.id
                  and ls.user_id = sp.owner_id
                  and ls.event_type = 'activity_completed'
            ) + (
                select count(*)
                from quiz_states qs
                where qs.programme_id = sp.id
                  and qs.user_id = sp.owner_id
            ),
            'total', sp.total_activities,
            'percent', case
                when sp.total_activities > 0
                then round((
                    (
                        select count(*)
                        from latest_states ls
                        where ls.programme_id = sp.id
                          and ls.user_id = sp.owner_id
                          and ls.event_type = 'activity_completed'
                    ) + (
                        select count(*)
                        from quiz_states qs
                        where qs.programme_id = sp.id
                          and qs.user_id = sp.owner_id
                    )
                ) * 100.0 / sp.total_activities)
                else 0
            end,
            'current_week', (
                select max(coalesce((ls.summary->>'week')::integer, 0))
                from latest_states ls
                where ls.programme_id = sp.id
                  and ls.user_id = sp.owner_id
            ),
            'current_milestone', (
                select ls.summary->>'milestone_id'
                from latest_states ls
                where ls.programme_id = sp.id
                  and ls.user_id = sp.owner_id
                  and ls.summary->>'milestone_id' is not null
                order by ls.revision desc, ls.occurred_at desc
                limit 1
            ),
            'estimated_minutes', (
                select coalesce(sum(distinct ls.estimated_minutes), 0)
                from latest_states ls
                where ls.programme_id = sp.id
                  and ls.user_id = sp.owner_id
                  and ls.event_type = 'activity_completed'
            )
        ) order by sp.title
    ), '[]'::jsonb)
    into v_programmes
    from shared_programmes sp;

    with
    shared_programmes as (
        select distinct p.id, p.owner_id, p.title
        from public.programme_visibility pv
        join public.programmes p on p.id = pv.programme_id
        where pv.connection_id = v_connection.id
          and pv.shared
          and p.owner_id in (v_uid, v_partner)
    )
    select coalesce(jsonb_agg(e), '[]'::jsonb)
    into v_timeline
    from (
        select ae.id,
               ae.user_id,
               ae.programme_id,
               sp.title as programme_title,
               ae.summary->>'title' as activity_title,
               ae.event_type,
               ae.occurred_at,
               ae.revision,
               ae.summary
        from public.activity_events ae
        join shared_programmes sp
          on sp.id = ae.programme_id and sp.owner_id = ae.user_id
        where ae.user_id in (v_uid, v_partner)
        order by ae.occurred_at desc, ae.recorded_at desc, ae.id desc
        limit 50
    ) e;

    return jsonb_build_object(
        'connection', jsonb_build_object(
            'id', v_connection.id,
            'partner_user_id', v_partner,
            'created_at', v_connection.created_at,
            'active', true
        ),
        'learners', v_learners,
        'programmes', v_programmes,
        'timeline', v_timeline,
        'generated_at', v_now,
        'empty_reason', null
    );
end;
$$;

create function public.get_shared_dashboard(p_connection_id uuid default null)
returns jsonb
language sql
security invoker
set search_path = ''
stable
as $$
    select private.get_shared_dashboard(p_connection_id);
$$;

revoke all on function private.get_shared_dashboard(uuid)
from public, anon, authenticated;
grant execute on function private.get_shared_dashboard(uuid) to authenticated;

revoke all on function public.get_shared_dashboard(uuid)
from public, anon, authenticated;
grant execute on function public.get_shared_dashboard(uuid) to authenticated;
