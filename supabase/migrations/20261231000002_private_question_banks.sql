-- Keep bank access scoped to the importing owner, including direct column reads.
drop policy if exists question_banks_select_shared on public.question_banks;
drop policy if exists question_bank_questions_select_shared on public.question_bank_questions;
-- question_banks_mutate_owner already includes SELECT.
create policy question_bank_questions_select_owner on public.question_bank_questions
for select to authenticated using (owner_id = (select auth.uid()));

-- Security-definer functions must also check ownership explicitly.
create or replace function public.list_question_banks()
returns jsonb language sql security definer stable set search_path = ''
as $$
    select coalesce(jsonb_agg(jsonb_build_object(
      'id',b.id,'title',b.title,'source_version',b.source_version,'source_metadata',b.source_metadata,
      'question_count',(select count(*) from public.question_bank_questions q where q.bank_id=b.id)
    ) order by b.title),'[]'::jsonb)
    from public.question_banks b where b.owner_id = auth.uid();
$$;

create or replace function public.get_question_bank(p_bank_id uuid)
returns jsonb language plpgsql security definer stable set search_path = ''
as $$
declare v_bank public.question_banks%rowtype;
begin
    if auth.uid() is null then raise exception 'not_authenticated' using errcode='28000'; end if;
    select * into v_bank from public.question_banks where id=p_bank_id and owner_id=auth.uid();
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
    where b.id=p_bank_id and b.owner_id=auth.uid() and q.question_key=p_question_key;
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
