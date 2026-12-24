-- GSoC Academy local database schema, version 3.
-- Curriculum content lives in files; learner state, minimal sync outbox and
-- the separate engineering question bank live here.

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS programmes (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    content_dir TEXT NOT NULL,
    content_kind TEXT NOT NULL DEFAULT 'programme'
        CHECK (content_kind IN ('legacy', 'programme')),
    total_days INTEGER NOT NULL CHECK (total_days >= 0),
    days_per_week INTEGER NOT NULL CHECK (days_per_week >= 1),
    daily_minutes INTEGER NOT NULL CHECK (daily_minutes >= 1),
    total_activities INTEGER NOT NULL DEFAULT 0 CHECK (total_activities >= 0),
    cloud_programme_id TEXT UNIQUE,
    shared INTEGER NOT NULL DEFAULT 0 CHECK (shared IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS programme_settings (
    programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (programme_id, key)
);

CREATE TABLE IF NOT EXISTS activity_progress (
    programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
    activity_id TEXT NOT NULL,
    completed INTEGER NOT NULL CHECK (completed IN (0, 1)),
    completed_at TEXT,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (programme_id, activity_id)
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id TEXT NOT NULL,
    content_version TEXT NOT NULL,
    scoring_version INTEGER NOT NULL CHECK (scoring_version >= 1),
    quiz_snapshot_json TEXT NOT NULL,
    answers_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score >= 0),
    max_score INTEGER NOT NULL CHECK (max_score > 0),
    passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
    submitted_at TEXT NOT NULL,
    programme_id TEXT NOT NULL REFERENCES programmes(id),
    attempt_ref TEXT NOT NULL UNIQUE,
    CHECK (score <= max_score)
);

CREATE INDEX IF NOT EXISTS idx_quiz_attempts_quiz_submitted
    ON quiz_attempts (quiz_id, submitted_at DESC);

CREATE INDEX IF NOT EXISTS idx_quiz_attempts_programme_submitted
    ON quiz_attempts (programme_id, submitted_at DESC);

CREATE TABLE IF NOT EXISTS activity_notes (
    activity_id TEXT PRIMARY KEY,
    body TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS outbox_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL CHECK (event_type IN (
        'activity_completed', 'activity_undone', 'quiz_attempt_recorded'
    )),
    activity_ref TEXT NOT NULL,
    activity_type TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    estimated_minutes INTEGER NOT NULL DEFAULT 0 CHECK (estimated_minutes >= 0),
    occurred_at TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    attempt_ref TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'synced', 'blocked', 'failed'
    )),
    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    next_attempt_at TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL,
    acked_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_outbox_events_status
    ON outbox_events (status, seq);

CREATE UNIQUE INDEX IF NOT EXISTS idx_outbox_events_attempt_ref
    ON outbox_events (attempt_ref) WHERE attempt_ref IS NOT NULL;

CREATE TABLE IF NOT EXISTS sync_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_banks (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    version TEXT NOT NULL,
    imported_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_bank_questions (
    bank_id TEXT NOT NULL REFERENCES question_banks(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL,
    type TEXT NOT NULL,
    prompt TEXT NOT NULL,
    options_json TEXT,
    answer_json TEXT NOT NULL,
    explanation TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    source_ref TEXT,
    extra_json TEXT NOT NULL DEFAULT '{}',
    PRIMARY KEY (bank_id, question_id)
);

CREATE INDEX IF NOT EXISTS idx_question_bank_questions_type
    ON question_bank_questions (bank_id, type);
