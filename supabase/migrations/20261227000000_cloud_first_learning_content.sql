-- Cloud-first learning content foundation.
--
-- This migration is intentionally additive and MUST be reviewed and applied
-- only after the dry-run importer has produced a clean report.  It does not
-- modify Auth users or remove any legacy local-sync tables.

create schema if not exists private;

alter table public.programmes
    add column if not exists description text not null default '',
    add column if not exists content_version text;

create table public.programme_weeks (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null,
    week_number integer not null check (week_number between 1 and 52),
    title text not null,
    theme text,
    objectives jsonb not null default '[]'::jsonb
        check (jsonb_typeof(objectives) = 'array'),
    status text not null check (status in ('ready', 'outline')),
    unique (programme_id, week_number),
    unique (id, owner_id),
    foreign key (programme_id, owner_id)
        references public.programmes(id, owner_id) on delete cascade
);

create table public.activities (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null,
    week_id uuid not null,
    activity_key text not null check (char_length(activity_key) between 1 and 160),
    day_number integer not null check (day_number between 1 and 366),
    title text not null,
    activity_type text not null check (activity_type in (
        'lecture', 'lesson', 'notes', 'exercise', 'project_milestone', 'review', 'quiz'
    )),
    estimated_minutes integer not null check (estimated_minutes >= 0),
    body_markdown text,
    references_json jsonb not null default '[]'::jsonb
        check (jsonb_typeof(references_json) = 'array'),
    unique (programme_id, activity_key),
    unique (id, owner_id),
    foreign key (programme_id, owner_id)
        references public.programmes(id, owner_id) on delete cascade,
    foreign key (week_id, owner_id)
        references public.programme_weeks(id, owner_id) on delete cascade
);

create table public.curriculum_quizzes (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    programme_id uuid not null,
    activity_id uuid,
    quiz_key text not null check (char_length(quiz_key) between 1 and 160),
    title text not null,
    pass_percentage integer not null check (pass_percentage between 0 and 100),
    content_version text not null,
    unique (programme_id, quiz_key),
    unique (id, owner_id),
    foreign key (programme_id, owner_id)
        references public.programmes(id, owner_id) on delete cascade,
    foreign key (activity_id, owner_id)
        references public.activities(id, owner_id) on delete cascade
);

-- Answer keys stay in this table, which is never directly readable by browser
-- roles.  Taking/submitting quizzes is via owner-checked RPCs.
create table public.curriculum_quiz_questions (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    quiz_id uuid not null,
    question_key text not null,
    position integer not null check (position >= 1),
    question_type text not null check (question_type in (
        'single_choice', 'multi_choice', 'true_false', 'short_answer'
    )),
    prompt text not null,
    points integer not null check (points > 0),
    options jsonb not null default '[]'::jsonb check (jsonb_typeof(options) = 'array'),
    answer jsonb not null check (jsonb_typeof(answer) in ('array', 'object', 'string', 'boolean')),
    explanation text not null,
    unique (quiz_id, question_key),
    unique (quiz_id, position),
    foreign key (quiz_id, owner_id)
        references public.curriculum_quizzes(id, owner_id) on delete cascade
);

create table public.question_banks (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    import_key text not null check (char_length(import_key) between 1 and 160),
    title text not null,
    source_version text not null,
    source_metadata jsonb not null default '{}'::jsonb
        check (jsonb_typeof(source_metadata) = 'object'),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (owner_id, import_key),
    unique (id, owner_id)
);

create table public.question_bank_questions (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    bank_id uuid not null,
    question_key text not null,
    question_type text not null check (question_type in (
        'mcq', 'msq', 'nat', 'sql', 'comprehension_parent'
    )),
    prompt_markdown text not null,
    options jsonb,
    answer jsonb not null check (jsonb_typeof(answer) = 'object'),
    explanation_markdown text not null,
    hint_markdown text,
    topic_ids jsonb not null check (jsonb_typeof(topic_ids) = 'array'),
    week_number integer check (week_number >= 1),
    difficulty text,
    marks numeric check (marks is null or marks >= 0),
    parent_question_key text,
    order_in_parent integer check (order_in_parent is null or order_in_parent >= 1),
    provenance jsonb,
    extra_metadata jsonb not null default '{}'::jsonb
        check (jsonb_typeof(extra_metadata) = 'object'),
    unique (bank_id, question_key),
    foreign key (bank_id, owner_id)
        references public.question_banks(id, owner_id) on delete cascade
);

create table public.activity_progress (
    owner_id uuid not null references auth.users(id) on delete cascade,
    activity_id uuid not null,
    completed boolean not null default false,
    completed_at timestamptz,
    updated_at timestamptz not null default now(),
    primary key (owner_id, activity_id),
    foreign key (activity_id, owner_id)
        references public.activities(id, owner_id) on delete cascade,
    check ((completed and completed_at is not null) or not completed)
);

create table public.curriculum_quiz_attempts (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    quiz_id uuid not null,
    answers jsonb not null check (jsonb_typeof(answers) = 'object'),
    result jsonb not null check (jsonb_typeof(result) = 'object'),
    score numeric not null check (score >= 0),
    max_score numeric not null check (max_score > 0 and score <= max_score),
    submitted_at timestamptz not null default now(),
    foreign key (quiz_id, owner_id)
        references public.curriculum_quizzes(id, owner_id) on delete cascade
);

create table public.question_bank_attempts (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    bank_id uuid not null,
    mode text not null check (mode in ('practice', 'test')),
    answers jsonb not null check (jsonb_typeof(answers) = 'object'),
    result jsonb not null check (jsonb_typeof(result) = 'object'),
    score numeric not null check (score >= 0),
    max_score numeric not null check (max_score >= 0 and score <= max_score),
    submitted_at timestamptz not null default now(),
    foreign key (bank_id, owner_id)
        references public.question_banks(id, owner_id) on delete cascade
);

create table public.notes (
    id uuid primary key default gen_random_uuid(),
    owner_id uuid not null references auth.users(id) on delete cascade,
    activity_id uuid,
    body text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    foreign key (activity_id, owner_id)
        references public.activities(id, owner_id) on delete cascade
);

create index question_bank_questions_bank_filters_idx
    on public.question_bank_questions (bank_id, week_number, question_type);
create index question_bank_attempts_owner_bank_time_idx
    on public.question_bank_attempts (owner_id, bank_id, submitted_at desc);
create index curriculum_quiz_attempts_owner_quiz_time_idx
    on public.curriculum_quiz_attempts (owner_id, quiz_id, submitted_at desc);
create index activity_progress_owner_idx on public.activity_progress (owner_id, completed);

create trigger question_banks_touch_updated_at
before update on public.question_banks
for each row execute function private.touch_updated_at();
create trigger activity_progress_touch_updated_at
before update on public.activity_progress
for each row execute function private.touch_updated_at();
create trigger notes_touch_updated_at
before update on public.notes
for each row execute function private.touch_updated_at();

-- Direct browser access is limited to owner-safe records.  Content import is
-- service-role only and the browser never receives that credential.
alter table public.programme_weeks enable row level security;
alter table public.activities enable row level security;
alter table public.curriculum_quizzes enable row level security;
alter table public.curriculum_quiz_questions enable row level security;
alter table public.question_banks enable row level security;
alter table public.question_bank_questions enable row level security;
alter table public.activity_progress enable row level security;
alter table public.curriculum_quiz_attempts enable row level security;
alter table public.question_bank_attempts enable row level security;
alter table public.notes enable row level security;

create policy programme_weeks_owner on public.programme_weeks for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy activities_owner on public.activities for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy curriculum_quizzes_owner on public.curriculum_quizzes for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy question_banks_owner on public.question_banks for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy activity_progress_owner on public.activity_progress for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy curriculum_quiz_attempts_owner on public.curriculum_quiz_attempts for select to authenticated
using (owner_id = (select auth.uid()));
create policy question_bank_attempts_owner on public.question_bank_attempts for select to authenticated
using (owner_id = (select auth.uid()));
create policy notes_owner on public.notes for all to authenticated
using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

-- Answer-bearing rows are RPC-only.  No select/insert/update/delete grant is
-- given to authenticated or anonymous browser roles.
revoke all on public.curriculum_quiz_questions from public, anon, authenticated;
revoke all on public.question_bank_questions from public, anon, authenticated;
revoke insert, update, delete on public.curriculum_quiz_attempts from public, anon, authenticated;
revoke insert, update, delete on public.question_bank_attempts from public, anon, authenticated;

