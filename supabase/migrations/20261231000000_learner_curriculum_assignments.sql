-- Learner curriculum assignments (many-to-many).
--
-- Additive migration: creates a junction table connecting learners to the
-- reusable curriculum definitions in public.programmes.  A learner may be
-- assigned multiple programmes; a programme may be assigned to multiple
-- learners.  Historical progress, quiz attempts and start dates are stored
-- in their own tables keyed by (owner_id, programme_id) and are not touched.

create table if not exists public.learner_curriculum_assignments (
    owner_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null references public.programmes(id) on delete cascade,
    assigned_at timestamptz not null default now(),
    primary key (owner_id, programme_id)
);

alter table public.learner_curriculum_assignments enable row level security;

-- Learners read only their own assignments.  INSERT/UPDATE/DELETE are not
-- granted to authenticated users; administrators mutate through a
-- backend-only service-role client.
create policy learner_curriculum_assignments_select_own
on public.learner_curriculum_assignments for select to authenticated
using (owner_id = (select auth.uid()));

revoke all on table public.learner_curriculum_assignments from public, anon, authenticated;
grant select on table public.learner_curriculum_assignments to authenticated;

-- RPC: list every programme assigned to the authenticated learner, with
-- programme details joined in. auth.uid() reads the caller's JWT identity.
create or replace function public.get_learner_assigned_programmes()
returns jsonb language sql security definer stable set search_path = ''
as $$
    select coalesce(jsonb_agg(jsonb_build_object(
        'id', p.id,
        'client_key', p.client_key,
        'title', p.title,
        'description', p.description,
        'total_days', p.total_days,
        'total_activities', p.total_activities,
        'days_per_week', p.days_per_week,
        'daily_minutes', p.daily_minutes,
        'projects', p.projects,
        'assigned_at', a.assigned_at
    ) order by p.title), '[]'::jsonb)
    from public.learner_curriculum_assignments a
    join public.programmes p on p.id = a.programme_id
    where a.owner_id = auth.uid();
$$;

revoke all on function public.get_learner_assigned_programmes() from public, anon, authenticated;
grant execute on function public.get_learner_assigned_programmes() to authenticated;
