-- Allow every signed-in learner to discover the shared curriculum programme.
-- The cloud-first shared-read migration already made weeks, activities and
-- quizzes readable by authenticated users; the programme row is needed so the
-- app can resolve its content before loading those rows.

drop policy if exists programmes_select_shared on public.programmes;
create policy programmes_select_shared
on public.programmes for select
to authenticated
using (true);

revoke all on table public.programmes from public, anon;
grant select on table public.programmes to authenticated;
