-- Additive End-term support. Existing course content and scoring stay unchanged.
-- Do not expose the imported answer key to either browser role.
create table private.endterm_sets (
    quiz_id uuid primary key references public.curriculum_quizzes(id) on delete cascade,
    day_number integer not null check (day_number between 1 and 11),
    minutes integer not null check (minutes >= 0),
    questions jsonb not null check (jsonb_typeof(questions) = 'array'),
    grading jsonb not null check (jsonb_typeof(grading) = 'object')
);
revoke all on private.endterm_sets from public, anon, authenticated;
alter table private.endterm_sets enable row level security;

-- Restrict the new pack even where older authenticated shared-read policies exist.
create policy endterm_assigned on public.programmes as restrictive for select to authenticated
using (id <> '83238938-cfa8-5190-b888-10f055790079' or exists (
    select 1 from public.learner_curriculum_assignments a
    where a.owner_id = (select auth.uid()) and a.programme_id = programmes.id
));
create policy endterm_assigned on public.programme_weeks as restrictive for select to authenticated
using (programme_id <> '83238938-cfa8-5190-b888-10f055790079' or exists (
    select 1 from public.learner_curriculum_assignments a
    where a.owner_id = (select auth.uid()) and a.programme_id = programme_weeks.programme_id
));
create policy endterm_assigned on public.activities as restrictive for select to authenticated
using (programme_id <> '83238938-cfa8-5190-b888-10f055790079' or exists (
    select 1 from public.learner_curriculum_assignments a
    where a.owner_id = (select auth.uid()) and a.programme_id = activities.programme_id
));
create policy endterm_assigned on public.curriculum_quizzes as restrictive for select to authenticated
using (programme_id <> '83238938-cfa8-5190-b888-10f055790079' or exists (
    select 1 from public.learner_curriculum_assignments a
    where a.owner_id = (select auth.uid()) and a.programme_id = curriculum_quizzes.programme_id
));

create function public.get_endterm_quiz(p_quiz_id uuid)
returns jsonb language sql stable security definer set search_path = ''
as $$
    select jsonb_build_object(
        'id', q.id, 'title', q.title, 'activity_id', q.activity_id,
        'pass_percentage', q.pass_percentage, 'questions', s.questions,
        'day', s.day_number, 'minutes', s.minutes)
    from private.endterm_sets s
    join public.curriculum_quizzes q on q.id = s.quiz_id
    join public.learner_curriculum_assignments a on a.programme_id = q.programme_id
    where s.quiz_id = p_quiz_id and a.owner_id = auth.uid();
$$;

create function public.submit_endterm_quiz_attempt(
    p_quiz_id uuid, p_answers jsonb, p_submission_key text default null
) returns jsonb language plpgsql security definer set search_path = ''
as $$
declare
    learner uuid := auth.uid();
    pack private.endterm_sets%rowtype;
    q public.curriculum_quizzes%rowtype;
    saved public.curriculum_quiz_attempts%rowtype;
    item jsonb; k jsonb; response jsonb; expected jsonb; correct boolean;
    manual boolean; fresh boolean := true;
    points integer := 0; possible integer := 0;
    details jsonb := '[]'::jsonb;
begin
    select * into q from public.curriculum_quizzes where id = p_quiz_id;
    perform 1 from public.learner_curriculum_assignments a
      where a.programme_id = q.programme_id and a.owner_id = learner for share;
    if not found then raise exception 'programme_not_found' using errcode='42501'; end if;
    select * into strict pack from private.endterm_sets where quiz_id=p_quiz_id;
    if jsonb_typeof(p_answers) is distinct from 'object' or length(p_answers::text)>100000
       or length(p_submission_key)>200 then
        raise exception 'invalid_answers' using errcode='22023';
    end if;
    if exists (select 1 from jsonb_object_keys(p_answers) t(id) where not (pack.grading ? t.id))
    then raise exception 'unknown_question' using errcode='22023'; end if;
    if p_submission_key is not null then
        perform pg_advisory_xact_lock(hashtextextended(learner::text || p_quiz_id::text, 0));
        select * into saved from public.curriculum_quiz_attempts a
          where a.owner_id=learner and a.quiz_id=p_quiz_id
          and a.result->>'submission_key'=p_submission_key;
        if found then
            if saved.answers <> p_answers then
                raise exception 'idempotency_conflict' using errcode='PT409';
            end if;
            fresh := false;
        end if;
    end if;
    if fresh then
        for item in select value from jsonb_array_elements(pack.questions) loop
            k := pack.grading->(item->>'id');
            response := p_answers->(item->>'id');
            expected := k->'value';
            manual := k->>'kind'='sql';
            correct := false;
            if response is not null then
                if k->>'kind'='msq' then
                    if jsonb_typeof(response)<>'array' then raise exception 'invalid_options' using errcode='22023'; end if;
                    correct := response @> expected and expected @> response
                        and jsonb_array_length(response)=jsonb_array_length(expected);
                elsif k->>'kind'='nat' then
                    if trim(response#>>'{}') ~ '^[+-]?([0-9]{1,40}([.][0-9]{0,40})?|[.][0-9]{1,40})$' then
                        correct := abs((response#>>'{}')::numeric - (expected#>>'{}')::numeric)
                            <= (k->>'tolerance')::numeric;
                    end if;
                elsif not manual then
                    correct := response=expected;
                end if;
            end if;
            if not manual then possible := possible+1; end if;
            if correct then points := points+1; end if;
            details := details || jsonb_build_array(jsonb_build_object(
              'id',item->>'id','prompt',item->>'prompt','type',item->>'question_type',
              'submitted_answer',response,'answered',response is not null,
              'correct',correct,'manual',manual,'correct_answer',expected,
              'points_awarded',correct::int,'points_possible',(not manual)::int,
              'explanation',k->>'explanation'));
        end loop;
        insert into public.curriculum_quiz_attempts(owner_id,quiz_id,answers,result,score,max_score)
        values(learner,p_quiz_id,p_answers,jsonb_build_object(
          'submission_key',p_submission_key,'questions',details,
          'percentage',round(points*100.0/possible,2),
          'passed',points*100>=q.pass_percentage*possible,'pass_percentage',q.pass_percentage,
          'scoring_version',1),points,possible) returning * into saved;
        if q.activity_id is not null then
            insert into public.activity_progress(owner_id,activity_id,completed,completed_at)
            values(learner,q.activity_id,true,now())
            on conflict(owner_id,activity_id) do update set completed=true,
              completed_at=coalesce(public.activity_progress.completed_at,excluded.completed_at);
        end if;
    end if;
    return (saved.result - 'submission_key') || jsonb_build_object(
      'id',saved.id,'quiz_id',saved.quiz_id,'submitted_at',saved.submitted_at,
      'answers',saved.answers,'score',saved.score,'max_score',saved.max_score,'created',fresh);
end;
$$;

revoke all on function public.get_endterm_quiz(uuid),
    public.submit_endterm_quiz_attempt(uuid,jsonb,text) from public,anon,authenticated;
grant execute on function public.get_endterm_quiz(uuid),
    public.submit_endterm_quiz_attempt(uuid,jsonb,text) to authenticated;
grant select, insert, update, delete on public.learner_curriculum_assignments to service_role;
notify pgrst, 'reload schema';
