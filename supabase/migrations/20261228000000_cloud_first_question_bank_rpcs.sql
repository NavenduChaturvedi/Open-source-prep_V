-- Owner-checked question-bank read and submission RPCs.
-- Apply only after the cloud-first content foundation migration.

create or replace function private.question_bank_answer_is_correct(
    p_answer jsonb,
    p_response jsonb
)
returns boolean
language plpgsql
immutable
set search_path = ''
as $$
declare
    v_expected jsonb;
    v_received jsonb;
    v_value numeric;
    v_tolerance numeric;
begin
    if p_answer->>'type' = 'options' then
        v_expected := (
            select coalesce(jsonb_agg(value order by value), '[]'::jsonb)
            from jsonb_array_elements_text(p_answer->'option_ids') value
        );
        v_received := (
            select coalesce(jsonb_agg(value order by value), '[]'::jsonb)
            from jsonb_array_elements_text(
                case when jsonb_typeof(p_response) = 'array'
                     then p_response else '[]'::jsonb end
            ) value
        );
        return v_expected = v_received;
    end if;

    if p_answer->>'type' = 'numeric' then
        begin
            v_value := trim(p_response #>> '{}')::numeric;
            v_tolerance := coalesce((p_answer->>'tolerance')::numeric, 0);
            return abs(v_value - (p_answer->>'value')::numeric) <= v_tolerance;
        exception when others then
            return false;
        end;
    end if;

    if p_answer->>'type' = 'sql' then
        return regexp_replace(lower(trim(p_response #>> '{}')), '\s+', ' ', 'g')
             = regexp_replace(lower(trim(p_answer->>'reference_query')), '\s+', ' ', 'g');
    end if;

    return false;
end;
$$;

create or replace function public.get_owned_question_bank(p_bank_id uuid)
returns jsonb
language plpgsql
security definer
set search_path = ''
stable
as $$
declare
    v_uid uuid := auth.uid();
    v_bank public.question_banks%rowtype;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    select * into v_bank
    from public.question_banks
    where id = p_bank_id and owner_id = v_uid;
    if not found then
        raise exception 'question_bank_not_found' using errcode = 'P0002';
    end if;

    return jsonb_build_object(
        'id', v_bank.id,
        'title', v_bank.title,
        'source_version', v_bank.source_version,
        'questions', (
            select coalesce(jsonb_agg(jsonb_build_object(
                'id', q.id,
                'question_key', q.question_key,
                'question_type', q.question_type,
                'prompt_markdown', q.prompt_markdown,
                'options', q.options,
                'hint_markdown', q.hint_markdown,
                'topic_ids', q.topic_ids,
                'week_number', q.week_number,
                'difficulty', q.difficulty,
                'marks', q.marks,
                'parent_question_key', q.parent_question_key,
                'order_in_parent', q.order_in_parent,
                'provenance', q.provenance,
                'extra_metadata', q.extra_metadata
            ) order by q.week_number nulls last, q.question_key), '[]'::jsonb)
            from public.question_bank_questions q
            where q.bank_id = v_bank.id and q.owner_id = v_uid
        )
    );
end;
$$;

create or replace function public.submit_question_bank_attempt(
    p_bank_id uuid,
    p_mode text,
    p_answers jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_uid uuid := auth.uid();
    v_bank public.question_banks%rowtype;
    v_pair record;
    v_question public.question_bank_questions%rowtype;
    v_score numeric := 0;
    v_max_score numeric := 0;
    v_correct boolean;
    v_results jsonb := '{}'::jsonb;
    v_attempt_id uuid;
begin
    if v_uid is null then
        raise exception 'not_authenticated' using errcode = '28000';
    end if;
    if p_mode not in ('practice', 'test') or jsonb_typeof(p_answers) <> 'object' then
        raise exception 'invalid_attempt' using errcode = '22023';
    end if;
    select * into v_bank from public.question_banks
    where id = p_bank_id and owner_id = v_uid;
    if not found then
        raise exception 'question_bank_not_found' using errcode = 'P0002';
    end if;

    for v_pair in select key, value from jsonb_each(p_answers)
    loop
        select * into v_question from public.question_bank_questions
        where bank_id = v_bank.id and owner_id = v_uid and question_key = v_pair.key;
        if not found then
            raise exception 'unknown_question' using errcode = '22023';
        end if;
        v_correct := private.question_bank_answer_is_correct(v_question.answer, v_pair.value);
        v_max_score := v_max_score + coalesce(v_question.marks, 1);
        if v_correct then
            v_score := v_score + coalesce(v_question.marks, 1);
        end if;
        if p_mode = 'practice' then
            v_results := v_results || jsonb_build_object(
                v_question.question_key,
                jsonb_build_object('correct', v_correct, 'explanation_markdown', v_question.explanation_markdown)
            );
        end if;
    end loop;

    insert into public.question_bank_attempts (
        owner_id, bank_id, mode, answers, result, score, max_score
    ) values (
        v_uid, v_bank.id, p_mode, p_answers,
        jsonb_build_object('questions', v_results), v_score, v_max_score
    ) returning id into v_attempt_id;

    return jsonb_build_object(
        'attempt_id', v_attempt_id,
        'mode', p_mode,
        'score', v_score,
        'max_score', v_max_score,
        'results', case when p_mode = 'practice' then v_results else '{}'::jsonb end
    );
end;
$$;

revoke all on function private.question_bank_answer_is_correct(jsonb, jsonb)
from public, anon, authenticated;
grant execute on function public.get_owned_question_bank(uuid) to authenticated;
grant execute on function public.submit_question_bank_attempt(uuid, text, jsonb) to authenticated;
revoke all on function public.get_owned_question_bank(uuid)
from public, anon;
revoke all on function public.submit_question_bank_attempt(uuid, text, jsonb)
from public, anon;
