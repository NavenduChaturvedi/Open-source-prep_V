-- Never return importer-only option correctness flags to browser clients.

create or replace function private.sanitize_question_bank_options(p_options jsonb)
returns jsonb
language sql
immutable
set search_path = ''
as $$
    select case
        when p_options is null then null
        else coalesce(jsonb_agg(jsonb_build_object(
            'id', item->>'id',
            'text_md', item->>'text_md'
        ) order by ordinality), '[]'::jsonb)
    end
    from jsonb_array_elements(p_options) with ordinality as options(item, ordinality);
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
                'options', private.sanitize_question_bank_options(q.options),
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

revoke all on function private.sanitize_question_bank_options(jsonb)
from public, anon, authenticated;
