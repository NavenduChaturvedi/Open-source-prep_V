-- Cloud-first shared-read and learner-progress support.
-- Additive migration: public content is readable, protected answers stay RPC-only.
-- Fully idempotent: safe to re-apply after a partial run.

alter table public.programmes
    add column if not exists start_date date,
    add column if not exists days_per_week integer check (days_per_week is null or days_per_week between 1 and 31),
    add column if not exists daily_minutes integer check (daily_minutes is null or daily_minutes between 1 and 1440),
    add column if not exists projects jsonb not null default '[]'::jsonb
        check (jsonb_typeof(projects) = 'array');

alter table public.activities
    add column if not exists day_title text,
    add column if not exists day_goal text;

create table if not exists public.learner_programme_settings (
    owner_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null references public.programmes(id) on delete cascade,
    start_date date,
    updated_at timestamptz not null default now(),
    primary key (owner_id, programme_id)
);

alter table public.learner_programme_settings enable row level security;
drop policy if exists learner_programme_settings_owner on public.learner_programme_settings;
create policy learner_programme_settings_owner
on public.learner_programme_settings for all to authenticated
using (owner_id = (select auth.uid()))
with check (owner_id = (select auth.uid()));

revoke all on table public.learner_programme_settings from public, anon, authenticated;
grant select, insert, update, delete on table public.learner_programme_settings to authenticated;

-- Authenticated users may read shared curriculum tables; answer-bearing tables remain revoked.
drop policy if exists programme_weeks_select_shared on public.programme_weeks;
drop policy if exists programme_weeks_mutate_owner on public.programme_weeks;
create policy programme_weeks_select_shared on public.programme_weeks for select to authenticated using (true);
create policy programme_weeks_mutate_owner on public.programme_weeks for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

drop policy if exists activities_select_shared on public.activities;
drop policy if exists activities_mutate_owner on public.activities;
create policy activities_select_shared on public.activities for select to authenticated using (true);
create policy activities_mutate_owner on public.activities for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

drop policy if exists curriculum_quizzes_select_shared on public.curriculum_quizzes;
drop policy if exists curriculum_quizzes_mutate_owner on public.curriculum_quizzes;
create policy curriculum_quizzes_select_shared on public.curriculum_quizzes for select to authenticated using (true);
create policy curriculum_quizzes_mutate_owner on public.curriculum_quizzes for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

drop policy if exists question_banks_select_shared on public.question_banks;
drop policy if exists question_banks_mutate_owner on public.question_banks;
create policy question_banks_select_shared on public.question_banks for select to authenticated using (true);
create policy question_banks_mutate_owner on public.question_banks for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

revoke all on table public.programme_weeks, public.activities,
    public.curriculum_quizzes, public.question_banks from public, anon;
grant select on table public.programme_weeks, public.activities,
    public.curriculum_quizzes, public.question_banks to authenticated;

-- Answer-bearing question tables keep direct SELECT revoked; RPCs access them
-- security-definer and sanitize before returning to the browser.
drop policy if exists question_bank_questions_select_shared on public.question_bank_questions;
create policy question_bank_questions_select_shared on public.question_bank_questions for select to authenticated
using (true);
drop policy if exists curriculum_quiz_questions_select_shared on public.curriculum_quiz_questions;
create policy curriculum_quiz_questions_select_shared on public.curriculum_quiz_questions for select to authenticated
using (true);

-- Column-level grants: authenticated can read non-answer columns directly, but
-- answer/explanation columns stay revoked so they are never exposed outside RPCs.
grant select (
    id, question_key, question_type, prompt_markdown, options, hint_markdown,
    topic_ids, week_number, difficulty, marks, parent_question_key,
    order_in_parent, provenance, extra_metadata
) on table public.question_bank_questions to authenticated;
grant select (
    id, question_key, question_type, prompt, points, options
) on table public.curriculum_quiz_questions to authenticated;
revoke select (answer, explanation_markdown) on table public.question_bank_questions from authenticated;
revoke select (answer, explanation) on table public.curriculum_quiz_questions from authenticated;

-- Cross-owner learner progress and attempts reference shared content by ID.
alter table public.activity_progress
    drop constraint if exists activity_progress_activity_id_owner_id_fkey,
    drop constraint if exists activity_progress_activity_id_fkey;
alter table public.curriculum_quiz_attempts
    drop constraint if exists curriculum_quiz_attempts_quiz_id_owner_id_fkey,
    drop constraint if exists curriculum_quiz_attempts_quiz_id_fkey;
alter table public.question_bank_attempts
    drop constraint if exists question_bank_attempts_bank_id_owner_id_fkey,
    drop constraint if exists question_bank_attempts_bank_id_fkey;

alter table public.activity_progress
    add constraint activity_progress_activity_id_fkey
    foreign key (activity_id) references public.activities(id) on delete cascade;
alter table public.curriculum_quiz_attempts
    add constraint curriculum_quiz_attempts_quiz_id_fkey
    foreign key (quiz_id) references public.curriculum_quizzes(id) on delete cascade;
alter table public.question_bank_attempts
    add constraint question_bank_attempts_bank_id_fkey
    foreign key (bank_id) references public.question_banks(id) on delete cascade;

-- Learner-owned start-date RPCs.
create or replace function public.get_learner_start_date(p_programme_id uuid)
returns date language sql security definer stable set search_path = ''
as $$
    select s.start_date
    from public.learner_programme_settings s
    where s.owner_id = auth.uid() and s.programme_id = p_programme_id
    limit 1;
$$;

create or replace function public.set_learner_start_date(p_programme_id uuid, p_start_date date)
returns date language plpgsql security definer set search_path = ''
as $$
declare v_uid uuid := auth.uid();
begin
    if v_uid is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    if p_programme_id is null or p_start_date is null then raise exception 'invalid_request' using errcode='22023'; end if;
    if not exists (select 1 from public.programmes p where p.id=p_programme_id) then
        raise exception 'programme_not_found' using errcode='P0002';
    end if;
    insert into public.learner_programme_settings(owner_id,programme_id,start_date)
    values(v_uid,p_programme_id,p_start_date)
    on conflict(owner_id,programme_id) do update set start_date=excluded.start_date, updated_at=now();
    return p_start_date;
end;
$$;

revoke all on function public.get_learner_start_date(uuid), public.set_learner_start_date(uuid,date)
from public, anon, authenticated;
grant execute on function public.get_learner_start_date(uuid), public.set_learner_start_date(uuid,date) to authenticated;

-- Shared question-bank list/detail/check RPCs.
create or replace function public.list_question_banks()
returns jsonb language sql security definer stable set search_path = ''
as $$
    select coalesce(jsonb_agg(jsonb_build_object(
      'id',b.id,'title',b.title,'source_version',b.source_version,'source_metadata',b.source_metadata,
      'question_count',(select count(*) from public.question_bank_questions q where q.bank_id=b.id)
    ) order by b.title),'[]'::jsonb)
    from public.question_banks b;
$$;

create or replace function public.get_question_bank(p_bank_id uuid)
returns jsonb language plpgsql security definer stable set search_path = ''
as $$
declare v_bank public.question_banks%rowtype;
begin
    if auth.uid() is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    select * into v_bank from public.question_banks where id=p_bank_id;
    if not found then raise exception 'question_bank_not_found' using errcode='P0002'; end if;
    return jsonb_build_object(
      'id',v_bank.id,'title',v_bank.title,'source_version',v_bank.source_version,
      'questions',coalesce((select jsonb_agg(jsonb_build_object(
        'id',q.id,'question_key',q.question_key,'question_type',q.question_type,
        'prompt_markdown',q.prompt_markdown,
        'options',private.sanitize_question_bank_options(q.options),
        'hint_markdown',q.hint_markdown,'topic_ids',q.topic_ids,'week_number',q.week_number,
        'difficulty',q.difficulty,'marks',q.marks,'parent_question_key',q.parent_question_key,
        'order_in_parent',q.order_in_parent,'provenance',q.provenance,'extra_metadata',q.extra_metadata
      ) order by q.week_number nulls last,q.question_key) from public.question_bank_questions q where q.bank_id=v_bank.id),'[]'::jsonb)
    );
end;
$$;

create or replace function public.check_question_bank_answer(p_bank_id uuid,p_question_key text,p_response jsonb)
returns jsonb language plpgsql security definer set search_path = ''
as $$
declare v_question public.question_bank_questions%rowtype;
begin
    if auth.uid() is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    select q.* into v_question
    from public.question_bank_questions q
    join public.question_banks b on b.id=q.bank_id
    where b.id=p_bank_id and q.question_key=p_question_key;
    if not found then raise exception 'question_not_found' using errcode='P0002'; end if;
    return jsonb_build_object(
      'correct',private.question_bank_answer_is_correct(v_question.answer,p_response),
      'explanation_markdown',v_question.explanation_markdown
    );
end;
$$;

revoke all on function public.list_question_banks(), public.get_question_bank(uuid), public.check_question_bank_answer(uuid,text,jsonb)
from public, anon, authenticated;
grant execute on function public.list_question_banks(), public.get_question_bank(uuid), public.check_question_bank_answer(uuid,text,jsonb) to authenticated;

-- Curriculum quiz get/list/submit RPCs.
create or replace function public.get_curriculum_quiz(p_quiz_id uuid)
returns jsonb language plpgsql security definer stable set search_path = ''
as $$
declare v_quiz public.curriculum_quizzes%rowtype;
begin
    if auth.uid() is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    select * into v_quiz from public.curriculum_quizzes where id=p_quiz_id;
    if not found then raise exception 'quiz_not_found' using errcode='P0002'; end if;
    return jsonb_build_object(
      'id',v_quiz.id,'title',v_quiz.title,'pass_percentage',v_quiz.pass_percentage,
      'activity_id',v_quiz.activity_id,
      'questions',coalesce((select jsonb_agg(jsonb_build_object(
        'id',q.question_key,'question_key',q.question_key,'question_type',q.question_type,
        'prompt',q.prompt,'points',q.points,'options',q.options
      ) order by q.position) from public.curriculum_quiz_questions q where q.quiz_id=v_quiz.id),'[]'::jsonb)
    );
end;
$$;

create or replace function public.submit_curriculum_quiz_attempt(p_quiz_id uuid,p_answers jsonb,p_submission_key text default null)
returns jsonb language plpgsql security definer set search_path = ''
as $$
declare v_uid uuid:=auth.uid(); v_quiz public.curriculum_quizzes%rowtype;
 v_question public.curriculum_quiz_questions%rowtype; v_pair record; v_answer jsonb; v_submitted jsonb;
 v_score numeric:=0; v_max numeric:=0; v_correct boolean; v_results jsonb:='[]'::jsonb;
 v_attempt uuid; v_existing public.curriculum_quiz_attempts%rowtype;
begin
    if v_uid is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    if jsonb_typeof(p_answers)<> 'object' then raise exception 'invalid_answers' using errcode='22023'; end if;
    select * into v_quiz from public.curriculum_quizzes where id=p_quiz_id;
    if not found then raise exception 'quiz_not_found' using errcode='P0002'; end if;

    if p_submission_key is not null then
      select * into v_existing from public.curriculum_quiz_attempts
      where owner_id=v_uid and quiz_id=p_quiz_id and result->>'submission_key'=p_submission_key;
      if found then
        if v_existing.answers<>p_answers then raise exception 'idempotency_conflict' using errcode='40900'; end if;
        return jsonb_build_object(
          'id',v_existing.id,'quiz_id',p_quiz_id,'submitted_at',v_existing.submitted_at,
          'score',v_existing.score,'max_score',v_existing.max_score,
          'percentage',v_existing.result->'percentage','passed',v_existing.result->'passed',
          'pass_percentage',v_existing.result->'pass_percentage','answers',v_existing.answers,
          'questions',v_existing.result->'questions','created',false
        );
      end if;
    end if;

    for v_pair in select key,value from jsonb_each(p_answers) loop
      select * into v_question from public.curriculum_quiz_questions q
      where q.quiz_id=p_quiz_id and q.question_key=v_pair.key;
      if not found then raise exception 'unknown_question' using errcode='22023'; end if;
      v_answer:=v_question.answer; v_submitted:=v_pair.value;
      v_correct:=case
        when v_question.question_type='single_choice' then v_submitted#>>'{}'=v_answer->>'value'
        when v_question.question_type='multi_choice' then (
          select coalesce(jsonb_agg(value order by value),'[]'::jsonb) from jsonb_array_elements_text(v_submitted)
        )=(select coalesce(jsonb_agg(value order by value),'[]'::jsonb)
           from jsonb_array_elements_text(case when jsonb_typeof(v_answer->'value')='array' then v_answer->'value' else '[]'::jsonb end))
        when v_question.question_type='true_false' then v_submitted#>>'{}'=v_answer->>'value'
        when v_question.question_type='short_answer' then exists(
          select 1 from jsonb_array_elements_text(v_answer->'accepted_answers') x
          where lower(trim(v_submitted#>>'{}'))=lower(trim(x)))
        else false end;
      v_max:=v_max+v_question.points;
      if v_correct then v_score:=v_score+v_question.points; end if;
      v_results:=v_results||jsonb_build_array(jsonb_build_object(
        'id',v_question.question_key,'type',v_question.question_type,'prompt',v_question.prompt,
        'submitted_answer',v_submitted,'answered',true,'correct',v_correct,
        'points_awarded',case when v_correct then v_question.points else 0 end,
        'points_possible',v_question.points,'explanation',v_question.explanation,
        'correct_answer',v_answer->'value'
      ));
    end loop;

    insert into public.curriculum_quiz_attempts(owner_id,quiz_id,answers,result,score,max_score)
    values(v_uid,p_quiz_id,p_answers,jsonb_build_object(
      'submission_key',p_submission_key,'questions',v_results,
      'percentage',case when v_max>0 then round(v_score*100/v_max,2) else 0 end,
      'passed',(v_score*100>=v_quiz.pass_percentage*v_max),'pass_percentage',v_quiz.pass_percentage,
      'scoring_version',1,'score',v_score,'max_score',v_max
    ),v_score,v_max) returning id into v_attempt;

    insert into public.activity_progress(owner_id,activity_id,completed,completed_at,updated_at)
    select v_uid,v_quiz.activity_id,true,now(),now()
    where v_quiz.activity_id is not null
    on conflict(owner_id,activity_id) do update set
      completed=true,completed_at=coalesce(public.activity_progress.completed_at,excluded.completed_at),updated_at=now();

    return jsonb_build_object(
      'id',v_attempt,'quiz_id',p_quiz_id,'submitted_at',now(),
      'score',v_score,'max_score',v_max,
      'percentage',case when v_max>0 then round(v_score*100/v_max,2) else 0 end,
      'passed',(v_score*100>=v_quiz.pass_percentage*v_max),'pass_percentage',v_quiz.pass_percentage,
      'answers',p_answers,'questions',v_results,'created',true
    );
end;
$$;

create or replace function public.list_curriculum_quiz_attempts(p_quiz_id uuid)
returns jsonb language sql security definer stable set search_path = ''
as $$
    select coalesce(jsonb_agg(jsonb_build_object(
      'id',a.id,'quiz_id',a.quiz_id,'submitted_at',a.submitted_at,'score',a.score,'max_score',a.max_score,
      'percentage',a.result->'percentage','passed',a.result->'passed','pass_percentage',a.result->'pass_percentage',
      'answers',a.answers,'questions',a.result->'questions','created',false
    ) order by a.submitted_at desc,a.id desc),'[]'::jsonb)
    from public.curriculum_quiz_attempts a
    where a.owner_id=auth.uid() and a.quiz_id=p_quiz_id;
$$;

revoke all on function public.get_curriculum_quiz(uuid), public.submit_curriculum_quiz_attempt(uuid,jsonb,text), public.list_curriculum_quiz_attempts(uuid)
from public, anon, authenticated;
grant execute on function public.get_curriculum_quiz(uuid), public.submit_curriculum_quiz_attempt(uuid,jsonb,text), public.list_curriculum_quiz_attempts(uuid) to authenticated;
