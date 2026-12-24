-- GSoC Academy local database schema, version 1.
-- Curriculum content lives in files; only learner state is stored here.

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_progress (
    activity_id TEXT PRIMARY KEY,
    completed_at TEXT NOT NULL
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
    CHECK (score <= max_score)
);

CREATE INDEX IF NOT EXISTS idx_quiz_attempts_quiz_submitted
    ON quiz_attempts (quiz_id, submitted_at DESC);

CREATE TABLE IF NOT EXISTS activity_notes (
    activity_id TEXT PRIMARY KEY,
    body TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
